import hashlib
import threading
from decimal import Decimal
from enums import LedgerDirection, PaymentStatus
from models import LedgerEntry, PaymentTransaction
from providers import PSPAdapter


class PaymentGatewayService:
    def __init__(self, psp: PSPAdapter):
        self._psp = psp
        self._lock = threading.Lock()
        self._txs: dict[str, PaymentTransaction] = {}
        self._idempotency: dict[tuple[str, str], tuple[str, str]] = {}  # (merchant, key) -> (req_hash, tx_id)
        self.ledger: list[LedgerEntry] = []

    def _hash_req(self, amount: Decimal, currency: str) -> str:
        return hashlib.sha256(f"{amount}:{currency}".encode()).hexdigest()

    def charge(
        self,
        merchant_id: str,
        amount: Decimal,
        currency: str,
        idempotency_key: str,
    ) -> PaymentTransaction:
        if amount <= Decimal("0"):
            raise ValueError("amount must be > 0")
        amt = amount.quantize(Decimal("0.01"))
        req_hash = self._hash_req(amt, currency)

        with self._lock:
            idem_key = (merchant_id, idempotency_key)
            if idem_key in self._idempotency:
                prev_hash, prev_tx_id = self._idempotency[idem_key]
                if prev_hash != req_hash:
                    raise ValueError("Idempotency-Key reused with different payload")
                return self._txs[prev_tx_id]

            tx = PaymentTransaction(merchant_id=merchant_id, amount=amt, currency=currency, idempotency_key=idempotency_key)
            self._txs[tx.tx_id] = tx
            self._idempotency[idem_key] = (req_hash, tx.tx_id)

        ok = self._psp.execute_charge(amt, currency, idempotency_key)

        with self._lock:
            if ok:
                tx.status = PaymentStatus.CAPTURED
                self.ledger.append(LedgerEntry(tx.tx_id, "customer_card", LedgerDirection.DEBIT, amt))
                self.ledger.append(LedgerEntry(tx.tx_id, f"merchant:{merchant_id}", LedgerDirection.CREDIT, amt))
            else:
                tx.status = PaymentStatus.FAILED
            return tx

    def refund(self, tx_id: str, amount: Decimal) -> PaymentTransaction:
        amt = amount.quantize(Decimal("0.01"))
        if amt <= Decimal("0"):
            raise ValueError("Refund amount must be > 0")
        with self._lock:
            tx = self._txs[tx_id]
            if tx.status not in (PaymentStatus.CAPTURED, PaymentStatus.REFUNDED):
                raise ValueError("Only captured payments can be refunded")
            if tx.refunded_amount + amt > tx.amount:
                raise ValueError("Refund exceeds captured amount")

        if not self._psp.execute_refund(tx_id, amt):
            raise RuntimeError("PSP refund failed")

        with self._lock:
            tx.refunded_amount += amt
            tx.status = PaymentStatus.REFUNDED
            self.ledger.append(LedgerEntry(tx.tx_id, f"merchant:{tx.merchant_id}", LedgerDirection.DEBIT, amt))
            self.ledger.append(LedgerEntry(tx.tx_id, "customer_card", LedgerDirection.CREDIT, amt))
            return tx
