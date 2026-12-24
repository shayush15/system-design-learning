from decimal import Decimal

from atm_service import ATMController
from bank_service import BankGateway
from dispenser import CashDispenser
from enums import CardLockedError, DispenserJamError, InvalidPinError


def main() -> None:
    bank = BankGateway()
    bank.register_account("ACC-101", "Alice", Decimal("25000.00"))
    bank.register_card("CARD-101", "ACC-101", "4321")

    bank.register_account("ACC-102", "Bob", Decimal("10000.00"))
    bank.register_card("CARD-102", "ACC-102", "9999")

    dispenser = CashDispenser(count_2000=5, count_500=10, count_100=20)
    atm = ATMController("ATM-BLR-01", bank, dispenser)

    print(f"[1] Initial ATM State: {atm.state.value}, Cash: {dispenser.total_cash()}")
    atm.insert_card("CARD-101")
    atm.enter_pin("4321")
    print(f"[2] Alice Balance: {atm.check_balance()}")

    receipt = atm.withdraw(Decimal("3600"), idempotency_key="idem-001")
    print(
        f"[3] Withdrew {receipt.amount} -> Notes: "
        f"{ {k.value: v for k, v in receipt.dispensed_notes.items()} }, "
        f"Balance After: {receipt.balance_after}"
    )
    print(f"[4] ATM State after card auto-eject: {atm.state.value}")

    # Simulate PIN Lockout on Bob's card
    atm.insert_card("CARD-102")
    for attempt in range(3):
        try:
            atm.enter_pin("0000")
        except InvalidPinError as exc:
            print(f"[5.{attempt+1}] Expected PIN error: {exc}")
        except CardLockedError as exc:
            print(f"[5.{attempt+1}] Card locked: {exc}")

    # Simulate Dispenser Jam + Saga Ledger Rollback
    dispenser.simulate_jam = True
    atm.insert_card("CARD-101")
    atm.enter_pin("4321")
    try:
        atm.withdraw(Decimal("500"), idempotency_key="idem-002")
    except DispenserJamError as exc:
        print(f"[6] Jam caught: {exc}")

    print(
        f"[7] Alice Balance after rollback: {bank.get_balance('CARD-101')}, "
        f"ATM State: {atm.state.value}"
    )


if __name__ == "__main__":
    main()
