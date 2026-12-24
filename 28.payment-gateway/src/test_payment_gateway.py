import unittest
from decimal import Decimal
from enums import LedgerDirection, PaymentStatus
from providers import MockPSPAdapter
from service import PaymentGatewayService


class TestPaymentGateway(unittest.TestCase):
    def test_idempotency_double_entry_ledger_and_refund_guard(self):
        psp = MockPSPAdapter()
        gw = PaymentGatewayService(psp)
        tx = gw.charge("m1", Decimal("50.00"), "USD", "k1")
        tx_retry = gw.charge("m1", Decimal("50.00"), "USD", "k1")
        self.assertEqual(tx.tx_id, tx_retry.tx_id)
        self.assertEqual(psp.charge_calls, 1)

        with self.assertRaises(ValueError):
            gw.charge("m1", Decimal("99.00"), "USD", "k1")

        gw.refund(tx.tx_id, Decimal("20.00"))
        self.assertEqual(tx.status, PaymentStatus.REFUNDED)
        with self.assertRaises(ValueError):
            gw.refund(tx.tx_id, Decimal("35.00"))

        debits = sum(e.amount for e in gw.ledger if e.direction == LedgerDirection.DEBIT)
        credits = sum(e.amount for e in gw.ledger if e.direction == LedgerDirection.CREDIT)
        self.assertEqual(debits, credits)


if __name__ == "__main__":
    unittest.main()
