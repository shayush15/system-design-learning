from decimal import Decimal
from providers import MockPSPAdapter
from service import PaymentGatewayService


def run_demo() -> None:
    print("=== Payment Gateway Simulation ===")
    psp = MockPSPAdapter()
    gw = PaymentGatewayService(psp)
    tx1 = gw.charge("m_acme", Decimal("99.50"), "USD", "idem_001")
    tx2 = gw.charge("m_acme", Decimal("99.50"), "USD", "idem_001")
    print(f"Charge: {tx1.tx_id} ({tx1.status.value}) | Retry same ID: {tx1.tx_id == tx2.tx_id} | PSP calls: {psp.charge_calls}")
    gw.refund(tx1.tx_id, Decimal("25.00"))
    print(f"After partial refund -> refunded: ${tx1.refunded_amount} | ledger entries: {len(gw.ledger)}")


if __name__ == "__main__":
    run_demo()
