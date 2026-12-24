import math
import threading
from datetime import datetime
from decimal import Decimal
from enums import ReservationStatus, VehicleType
from models import Reservation, Vehicle


class CarRentalService:
    def __init__(self):
        self._lock = threading.Lock()
        self._vehicles: dict[str, Vehicle] = {}
        self._reservations: dict[str, Reservation] = {}

    def add_vehicle(self, vehicle: Vehicle) -> None:
        with self._lock:
            self._vehicles[vehicle.vehicle_id] = vehicle

    def _overlaps(self, vehicle_id: str, start: datetime, end: datetime) -> bool:
        for r in self._reservations.values():
            if r.vehicle_id == vehicle_id and r.status == ReservationStatus.CONFIRMED:
                if start < r.end_time and end > r.start_time:
                    return True
        return False

    def search_available(self, v_type: VehicleType, start: datetime, end: datetime) -> list[Vehicle]:
        with self._lock:
            return [
                v for v in self._vehicles.values()
                if v.vehicle_type == v_type and not self._overlaps(v.vehicle_id, start, end)
            ]

    def reserve(self, user_id: str, vehicle_id: str, start: datetime, end: datetime) -> Reservation:
        if end <= start:
            raise ValueError("end_time must be after start_time")
        with self._lock:
            v = self._vehicles[vehicle_id]
            if self._overlaps(vehicle_id, start, end):
                raise ValueError("Vehicle already reserved for overlapping dates")
            days = max(1, math.ceil((end - start).total_seconds() / 86400))
            cost = (v.daily_rate * Decimal(days)).quantize(Decimal("0.01"))
            res = Reservation(user_id, vehicle_id, start, end, cost)
            self._reservations[res.reservation_id] = res
            return res

    def cancel(self, reservation_id: str) -> None:
        with self._lock:
            self._reservations[reservation_id].status = ReservationStatus.CANCELLED
