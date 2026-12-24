import threading
from typing import Optional
from enums import SpotType, VEHICLE_SPOT_COMPATIBILITY
from models_vehicle import Vehicle


class ParkingSpot:
    """Thread-safe parking spot enforcing atomic check-and-assign/release."""

    def __init__(self, spot_id: str, floor_number: int, spot_type: SpotType, distance_from_entry: int = 0):
        self.spot_id = spot_id
        self.floor_number = floor_number
        self.spot_type = spot_type
        self.distance_from_entry = distance_from_entry
        self._is_free = True
        self._vehicle: Optional[Vehicle] = None
        self._lock = threading.Lock()

    @property
    def is_free(self) -> bool:
        with self._lock:
            return self._is_free

    @property
    def current_vehicle(self) -> Optional[Vehicle]:
        with self._lock:
            return self._vehicle

    def can_fit(self, vehicle: Vehicle) -> bool:
        compatible = VEHICLE_SPOT_COMPATIBILITY.get(vehicle.vehicle_type, ())
        return self.spot_type in compatible

    def try_assign_vehicle(self, vehicle: Vehicle) -> bool:
        """Atomically verifies compatibility & vacancy under lock before assigning."""
        if not self.can_fit(vehicle):
            return False
        with self._lock:
            if not self._is_free:
                return False
            self._vehicle = vehicle
            self._is_free = False
            return True

    def release_vehicle(self) -> bool:
        """Atomically releases the spot. Returns False if it was already free."""
        with self._lock:
            if self._is_free:
                return False
            self._vehicle = None
            self._is_free = True
            return True

    def __repr__(self) -> str:
        return f"ParkingSpot(id={self.spot_id!r}, type={self.spot_type.value}, free={self._is_free})"
