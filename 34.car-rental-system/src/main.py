from datetime import datetime, timedelta, timezone
from decimal import Decimal
from enums import VehicleType
from models import Vehicle
from service import CarRentalService


def run_demo() -> None:
    print("=== Car Rental Simulation ===")
    svc = CarRentalService()
    svc.add_vehicle(Vehicle("V1", "Tesla Model 3", VehicleType.EV, Decimal("75.00")))
    t0 = datetime.now(timezone.utc)
    res = svc.reserve("u1", "V1", t0, t0 + timedelta(days=3))
    print(f"Reserved {res.vehicle_id} ({res.reservation_id}) for ${res.total_cost}")


if __name__ == "__main__":
    run_demo()
