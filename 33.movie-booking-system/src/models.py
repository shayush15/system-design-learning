import uuid
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enums import SeatStatus


@dataclass
class ShowSeat:
    seat_id: str
    price: Decimal
    status: SeatStatus = SeatStatus.AVAILABLE
    locked_by: str | None = None
    lock_expires_at: datetime | None = None


@dataclass
class SeatHold:
    show_id: str
    user_id: str
    seat_ids: list[str]
    expires_at: datetime
    hold_id: str = field(default_factory=lambda: f"hld_{uuid.uuid4().hex[:8]}")


@dataclass(frozen=True)
class Booking:
    show_id: str
    user_id: str
    seat_ids: list[str]
    total_amount: Decimal
    booking_id: str = field(default_factory=lambda: f"bkg_{uuid.uuid4().hex[:8]}")
