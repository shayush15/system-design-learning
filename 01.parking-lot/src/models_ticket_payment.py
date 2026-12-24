import threading
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional
from enums import PaymentStatus, PaymentType, TicketStatus
from models_spot import ParkingSpot
from models_vehicle import Vehicle


class PaymentProcessor(ABC):
    """Port/interface so external gateways (Stripe, Razorpay) stay decoupled."""

    @abstractmethod
    def charge(self, amount: Decimal, method: PaymentType, idempotency_key: str) -> bool:
        pass


class MockPaymentProcessor(PaymentProcessor):
    def __init__(self, should_succeed: bool = True):
        self.should_succeed = should_succeed
        self._lock = threading.Lock()
        self._processed_keys: dict[str, Decimal] = {}

    def charge(self, amount: Decimal, method: PaymentType, idempotency_key: str) -> bool:
        with self._lock:
            # Idempotent retry: do not double-charge for the same key.
            if idempotency_key in self._processed_keys:
                return True
            if not self.should_succeed:
                return False
            self._processed_keys[idempotency_key] = amount
            return True


class Payment:
    def __init__(
        self,
        amount: Decimal,
        method: PaymentType,
        idempotency_key: Optional[str] = None,
    ):
        if amount < Decimal("0"):
            raise ValueError("Payment amount cannot be negative")
        self.payment_id = str(uuid.uuid4())
        self.amount = amount.quantize(Decimal("0.01"))
        self.method = method
        self.idempotency_key = idempotency_key or str(uuid.uuid4())
        self.timestamp = datetime.now(timezone.utc)
        self.status = PaymentStatus.PENDING

    def process(self, processor: PaymentProcessor) -> bool:
        success = processor.charge(self.amount, self.method, self.idempotency_key)
        self.status = PaymentStatus.SUCCESS if success else PaymentStatus.FAILED
        return success


class ParkingTicket:
    def __init__(self, vehicle: Vehicle, spot: ParkingSpot, entry_time: Optional[datetime] = None):
        self.ticket_id = f"tkt_{uuid.uuid4().hex[:10]}"
        self.vehicle = vehicle
        self.spot = spot
        self.floor_number = spot.floor_number
        self.entry_time = entry_time or datetime.now(timezone.utc)
        self.exit_time: Optional[datetime] = None
        self.status = TicketStatus.ACTIVE
        self.payment: Optional[Payment] = None
        self.lock = threading.Lock()
