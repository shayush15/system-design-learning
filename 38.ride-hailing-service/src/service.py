import threading
from decimal import Decimal
from enums import TripStatus
from models import Driver, GeoPoint, Trip


class RideHailingService:
    def __init__(self, base_fare: Decimal = Decimal("3.00"), per_km: Decimal = Decimal("1.50")):
        self._lock = threading.Lock()
        self._drivers: dict[str, Driver] = {}
        self._trips: dict[str, Trip] = {}
        self._base_fare = base_fare
        self._per_km = per_km

    def register_driver(self, driver: Driver) -> None:
        with self._lock:
            self._drivers[driver.driver_id] = driver

    def request_ride(
        self,
        rider_id: str,
        pickup: GeoPoint,
        dropoff: GeoPoint,
        surge_multiplier: Decimal = Decimal("1.0"),
    ) -> Trip:
        dist = Decimal(str(max(1.0, pickup.distance_km(dropoff))))
        fare = ((self._base_fare + dist * self._per_km) * surge_multiplier).quantize(Decimal("0.01"))

        with self._lock:
            free = [d for d in self._drivers.values() if d.available]
            if not free:
                raise RuntimeError("No drivers available nearby")
            driver = min(free, key=lambda d: d.location.distance_km(pickup))
            driver.available = False
            trip = Trip(rider_id, driver.driver_id, pickup, dropoff, fare)
            self._trips[trip.trip_id] = trip
            return trip

    def start_trip(self, trip_id: str) -> None:
        with self._lock:
            trip = self._trips[trip_id]
            if trip.status != TripStatus.MATCHED:
                raise ValueError("Trip must be MATCHED to start")
            trip.status = TripStatus.IN_PROGRESS

    def complete_trip(self, trip_id: str) -> Trip:
        with self._lock:
            trip = self._trips[trip_id]
            if trip.status != TripStatus.IN_PROGRESS:
                raise ValueError("Trip must be IN_PROGRESS to complete")
            trip.status = TripStatus.COMPLETED
            self._drivers[trip.driver_id].available = True
            self._drivers[trip.driver_id].location = trip.dropoff
            return trip
