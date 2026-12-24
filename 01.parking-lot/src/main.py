from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from enums import PaymentType, SpotType, VehicleType
from models_spot import ParkingSpot
from models_ticket_payment import MockPaymentProcessor
from models_vehicle import VehicleFactory
from observers import DisplayBoard, ParkingFloor
from parking_lot_service import ParkingLot
from pricing import (
    DailyPricingStrategy,
    HourlyPricingStrategy,
    LostTicketPricingStrategy,
    PeakHourPricingDecorator,
)


def build_sample_lot() -> ParkingLot:
    lot = ParkingLot(name="Downtown Plaza Garage")
    lot.publisher.add_observer(DisplayBoard("Main-Entrance-Board"))

    for floor_num in (1, 2):
        floor = ParkingFloor(floor_num, lot.publisher)
        floor.add_spot(ParkingSpot(f"F{floor_num}-M1", floor_num, SpotType.MOTORCYCLE, distance_from_entry=1))
        floor.add_spot(ParkingSpot(f"F{floor_num}-C1", floor_num, SpotType.COMPACT, distance_from_entry=2))
        floor.add_spot(ParkingSpot(f"F{floor_num}-E1", floor_num, SpotType.ELECTRIC, distance_from_entry=3))
        floor.add_spot(ParkingSpot(f"F{floor_num}-L1", floor_num, SpotType.LARGE, distance_from_entry=4))
        lot.add_floor(floor)
    return lot


def run_demo() -> None:
    print("=== Parking Lot System Simulation ===")
    lot = build_sample_lot()

    entry_base = datetime.now(timezone.utc) - timedelta(hours=2, minutes=15)
    car = VehicleFactory.create(VehicleType.CAR, "KA-01-AB-1111")
    ev = VehicleFactory.create(VehicleType.ELECTRIC_CAR, "KA-02-EV-2222")
    bike = VehicleFactory.create(VehicleType.MOTORCYCLE, "KA-03-BK-3333")

    t_car = lot.assign_spot(car, entry_time=entry_base)
    t_ev = lot.assign_spot(ev, entry_time=entry_base)
    t_bike = lot.assign_spot(bike, entry_time=entry_base)

    print(f"Car assigned: {t_car.spot.spot_id} | Ticket: {t_car.ticket_id}")
    print(f"EV assigned: {t_ev.spot.spot_id} | Ticket: {t_ev.ticket_id}")
    print(f"Bike assigned: {t_bike.spot.spot_id} | Ticket: {t_bike.ticket_id}")

    # Peak-hour hourly billing (3 started hours * $5 * 1.5 = $22.50)
    peak_hourly = PeakHourPricingDecorator(HourlyPricingStrategy(), multiplier=Decimal("1.50"))
    fee_car = lot.checkout(t_car.ticket_id, PaymentType.UPI, peak_hourly)
    print(f"Car checked out (Peak Hourly): ${fee_car}")

    # Daily billing (1 started day = $40.00)
    fee_ev = lot.checkout(t_ev.ticket_id, PaymentType.CARD, DailyPricingStrategy())
    print(f"EV checked out (Daily): ${fee_ev}")

    # Lost ticket lookup via license plate
    lost = lot.find_active_ticket_by_plate("KA-03-BK-3333")
    fee_lost = lot.checkout(
        lost.ticket_id,
        PaymentType.CASH,
        LostTicketPricingStrategy(Decimal("50.00")),
        mark_lost=True,
    )
    print(f"Lost ticket settled for bike: ${fee_lost}")

    print("\n=== Concurrency Stress Test (20 cars racing for 2 compact/large spots) ===")
    race_lot = ParkingLot(name="Race Test Lot")
    floor = ParkingFloor(1, race_lot.publisher)
    floor.add_spot(ParkingSpot("F1-C1", 1, SpotType.COMPACT))
    floor.add_spot(ParkingSpot("F1-L1", 1, SpotType.LARGE))
    race_lot.add_floor(floor)

    def try_park(i: int):
        v = VehicleFactory.create(VehicleType.CAR, f"RACE-{i:04d}")
        return race_lot.assign_spot(v)

    with ThreadPoolExecutor(max_workers=20) as pool:
        results = list(pool.map(try_park, range(20)))

    tickets = [t for t in results if t is not None]
    assigned_spots = {t.spot.spot_id for t in tickets}
    print(f"Issued tickets: {len(tickets)} | Unique spots assigned: {len(assigned_spots)}")
    assert len(tickets) == 2 and len(assigned_spots) == 2

    print("=== Payment Failure Rollback Check ===")
    failing_lot = ParkingLot(payment_processor=MockPaymentProcessor(should_succeed=False))
    f = ParkingFloor(1, failing_lot.publisher)
    f.add_spot(ParkingSpot("F1-C1", 1, SpotType.COMPACT))
    failing_lot.add_floor(f)
    t_fail = failing_lot.assign_spot(VehicleFactory.create(VehicleType.CAR, "FAIL-0001"))
    try:
        failing_lot.checkout(t_fail.ticket_id, PaymentType.CARD, HourlyPricingStrategy())
    except RuntimeError as exc:
        print(f"Expected failure handled cleanly: {exc} | Ticket status: {t_fail.status.value}")


if __name__ == "__main__":
    run_demo()
