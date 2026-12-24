from decimal import Decimal
from models import Driver, GeoPoint
from service import RideHailingService


def run_demo() -> None:
    print("=== Ride Hailing Simulation ===")
    svc = RideHailingService()
    svc.register_driver(Driver("D1", "Alex", GeoPoint(12.97, 77.59)))
    trip = svc.request_ride("R1", GeoPoint(12.971, 77.591), GeoPoint(12.99, 77.61), surge_multiplier=Decimal("1.5"))
    svc.start_trip(trip.trip_id)
    done = svc.complete_trip(trip.trip_id)
    print(f"Trip {done.trip_id} completed by {done.driver_id} | Fare: ${done.fare}")


if __name__ == "__main__":
    run_demo()
