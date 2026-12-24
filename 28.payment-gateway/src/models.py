import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enums import LedgerDirection, PaymentStatus


@dataclass
class PaymentTransaction:
    merchant_id: str
    amount: Decimal
    currency: str
    idempotency_key: str
    tx_id: str = field(default_factory=lambda: f"pay_{uuid.uuid4().hex[:10]}")
    status: PaymentStatus = PaymentStatus.PROCESSING
    refunded_amount: Decimal = Decimal("0.00")
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class LedgerEntry:
    tx_id: str
    account: str
    direction: LedgerDirection
    amount: Decimal
