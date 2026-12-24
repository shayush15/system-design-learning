import os
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

sys.path.insert(0, os.path.dirname(__file__))

from atm_service import ATMController
from bank_service import BankGateway
from dispenser import CashDispenser
from enums import (
    ATMStateType,
    CardLockedError,
    Denomination,
    DispenserJamError,
    InsufficientCashError,
    InsufficientFundsError,
    InvalidPinError,
    InvalidStateError,
    TransactionStatus,
)


class TestATMSystem(unittest.TestCase):
    def setUp(self) -> None:
        self.bank = BankGateway()
        self.bank.register_account("ACC-1", "Alice", Decimal("20000.00"))
        self.bank.register_card("CARD-1", "ACC-1", "1234")
        self.dispenser = CashDispenser(count_2000=5, count_500=10, count_100=20)
        self.atm = ATMController("ATM-01", self.bank, self.dispenser)

    def test_happy_path_withdrawal_and_cor_breakdown(self) -> None:
        self.assertEqual(self.atm.state, ATMStateType.IDLE)
        self.atm.insert_card("CARD-1")
        self.assertEqual(self.atm.state, ATMStateType.CARD_INSERTED)
        self.atm.enter_pin("1234")
        self.assertEqual(self.atm.state, ATMStateType.PIN_VERIFIED)

        receipt = self.atm.withdraw(Decimal("2600"), "key-1")
        self.assertEqual(receipt.status, TransactionStatus.COMPLETED)
        self.assertEqual(
            receipt.dispensed_notes,
            {
                Denomination.TWO_THOUSAND: 1,
                Denomination.FIVE_HUNDRED: 1,
                Denomination.ONE_HUNDRED: 1,
            },
        )
        self.assertEqual(receipt.balance_after, Decimal("17400.00"))
        self.assertEqual(self.atm.state, ATMStateType.IDLE)

    def test_invalid_state_transitions(self) -> None:
        with self.assertRaises(InvalidStateError):
            self.atm.enter_pin("1234")
        with self.assertRaises(InvalidStateError):
            self.atm.withdraw(Decimal("100"), "key-x")

        self.atm.insert_card("CARD-1")
        with self.assertRaises(InvalidStateError):
            self.atm.withdraw(Decimal("100"), "key-y")

    def test_pin_retry_lockout(self) -> None:
        self.atm.insert_card("CARD-1")
        with self.assertRaises(InvalidPinError):
            self.atm.enter_pin("0000")
        with self.assertRaises(InvalidPinError):
            self.atm.enter_pin("0000")
        with self.assertRaises(CardLockedError):
            self.atm.enter_pin("0000")

        self.assertEqual(self.atm.state, ATMStateType.IDLE)
        with self.assertRaises(CardLockedError):
            self.atm.insert_card("CARD-1")

    def test_insufficient_cash_does_not_debit_bank(self) -> None:
        self.atm.insert_card("CARD-1")
        self.atm.enter_pin("1234")
        with self.assertRaises(InsufficientCashError):
            self.atm.withdraw(Decimal("250"), "key-bad-denom")
        self.assertEqual(self.bank.get_balance("CARD-1"), Decimal("20000.00"))

    def test_insufficient_funds(self) -> None:
        self.bank.register_account("ACC-POOR", "Bob", Decimal("500.00"))
        self.bank.register_card("CARD-POOR", "ACC-POOR", "1111")
        self.atm.insert_card("CARD-POOR")
        self.atm.enter_pin("1111")
        with self.assertRaises(InsufficientFundsError):
            self.atm.withdraw(Decimal("1000"), "key-poor")
        self.assertEqual(self.bank.get_balance("CARD-POOR"), Decimal("500.00"))

    def test_dispenser_jam_triggers_ledger_rollback_and_out_of_service(self) -> None:
        self.dispenser.simulate_jam = True
        self.atm.insert_card("CARD-1")
        self.atm.enter_pin("1234")

        with self.assertRaises(DispenserJamError):
            self.atm.withdraw(Decimal("1000"), "key-jam")

        self.assertEqual(self.bank.get_balance("CARD-1"), Decimal("20000.00"))
        self.assertEqual(self.atm.state, ATMStateType.OUT_OF_SERVICE)
        ledger = self.bank.get_ledger("ACC-1")
        self.assertEqual(len(ledger), 2)
        self.assertEqual(ledger[0].status, TransactionStatus.REVERSED)

        with self.assertRaises(InvalidStateError):
            self.atm.insert_card("CARD-1")

    def test_bank_idempotency_under_concurrent_retries(self) -> None:
        def call_debit() -> str:
            entry = self.bank.authorize_debit(
                "CARD-1", "ATM-01", Decimal("500"), "same-idem-key"
            )
            return entry.transaction_id

        with ThreadPoolExecutor(max_workers=8) as pool:
            txn_ids = list(pool.map(lambda _: call_debit(), range(16)))

        self.assertEqual(len(set(txn_ids)), 1)
        self.assertEqual(self.bank.get_balance("CARD-1"), Decimal("19500.00"))


if __name__ == "__main__":
    unittest.main()
