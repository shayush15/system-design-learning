import uuid
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enums import ReservationStatus, VehicleType


@dataclass(frozen=True)
class Vehicle:
    vehicle_id: str
    model: str
    vehicle_type: VehicleType
    daily_rate: Decimal


@dataclass
class Reservation:
    user_id: str
    vehicle_id: str
    start_time: datetime
    end_time: datetime
    total_cost: Decimal
    reservation_id: str = field(default_factory=lambda: f"rnt_{uuid.uuid4().hex[:8]}")
    status: ReservationStatus = ReservationStatus.CONFIRMED
