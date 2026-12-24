import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from enums import PaymentType, SpotType, TicketStatus, VehicleType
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


class TestParkingLot(unittest.TestCase):
    def _make_lot(self, processor=None) -> ParkingLot:
        lot = ParkingLot(payment_processor=processor)
        lot.publisher.add_observer(DisplayBoard("TestBoard", verbose=False))
        floor1 = ParkingFloor(1, lot.publisher)
        floor1.add_spot(ParkingSpot("F1-M1", 1, SpotType.MOTORCYCLE, 1))
        floor1.add_spot(ParkingSpot("F1-C1", 1, SpotType.COMPACT, 2))
        floor1.add_spot(ParkingSpot("F1-L1", 1, SpotType.LARGE, 3))
        lot.add_floor(floor1)
        return lot

    def test_compatibility_fallback_and_full(self):
        lot = self._make_lot()
        t1 = lot.assign_spot(VehicleFactory.create(VehicleType.CAR, "CAR-1"))
        t2 = lot.assign_spot(VehicleFactory.create(VehicleType.CAR, "CAR-2"))
        t3 = lot.assign_spot(VehicleFactory.create(VehicleType.CAR, "CAR-3"))
        self.assertEqual(t1.spot.spot_type, SpotType.COMPACT)
        self.assertEqual(t2.spot.spot_type, SpotType.LARGE)  # fallback!
        self.assertIsNone(t3)  # cannot fit in MOTORCYCLE spot

    def test_duplicate_plate_rejected(self):
        lot = self._make_lot()
        lot.assign_spot(VehicleFactory.create(VehicleType.CAR, "DUP-1"))
        with self.assertRaises(ValueError):
            lot.assign_spot(VehicleFactory.create(VehicleType.CAR, "dup-1"))

    def test_pricing_strategies(self):
        lot = self._make_lot()
        entry = datetime(2026, 1, 1, 10, 0, tzinfo=timezone.utc)
        exit_ = entry + timedelta(hours=2, minutes=1)
        t = lot.assign_spot(VehicleFactory.create(VehicleType.CAR, "FEE-1"), entry_time=entry)
        t.exit_time = exit_

        self.assertEqual(HourlyPricingStrategy().calculate_fee(t), Decimal("15.00"))
        self.assertEqual(
            PeakHourPricingDecorator(HourlyPricingStrategy(), Decimal("1.5")).calculate_fee(t),
            Decimal("22.50"),
        )
        self.assertEqual(DailyPricingStrategy(Decimal("40.00")).calculate_fee(t), Decimal("40.00"))
        self.assertEqual(LostTicketPricingStrategy(Decimal("50.00")).calculate_fee(t), Decimal("50.00"))

    def test_payment_failure_keeps_ticket_active_and_spot_occupied(self):
        proc = MockPaymentProcessor(should_succeed=False)
        lot = self._make_lot(processor=proc)
        t = lot.assign_spot(VehicleFactory.create(VehicleType.CAR, "PAY-1"))
        with self.assertRaises(RuntimeError):
            lot.checkout(t.ticket_id, PaymentType.CARD, HourlyPricingStrategy())
        self.assertEqual(t.status, TicketStatus.ACTIVE)
        self.assertFalse(t.spot.is_free)
        self.assertEqual(lot.publisher.get_free_count(1, SpotType.COMPACT), 0)

        # Retry succeeds once gateway recovers.
        proc.should_succeed = True
        fee = lot.checkout(t.ticket_id, PaymentType.CARD, HourlyPricingStrategy())
        self.assertGreaterEqual(fee, Decimal("5.00"))
        self.assertEqual(t.status, TicketStatus.PAID)
        self.assertTrue(t.spot.is_free)
        self.assertEqual(lot.publisher.get_free_count(1, SpotType.COMPACT), 1)

    def test_concurrent_entry_no_double_booking(self):
        lot = self._make_lot()
        cars = [VehicleFactory.create(VehicleType.CAR, f"RACE-{i}") for i in range(30)]
        with ThreadPoolExecutor(max_workers=20) as pool:
            results = list(pool.map(lot.assign_spot, cars))
        tickets = [t for t in results if t is not None]
        self.assertEqual(len(tickets), 2)
        self.assertEqual(len({t.spot.spot_id for t in tickets}), 2)

    def test_concurrent_checkout_no_double_charge(self):
        lot = self._make_lot()
        t = lot.assign_spot(VehicleFactory.create(VehicleType.CAR, "CHK-1"))

        def do_checkout(_):
            try:
                lot.checkout(t.ticket_id, PaymentType.UPI, HourlyPricingStrategy())
                return "OK"
            except (ValueError, RuntimeError):
                return "REJECTED"

        with ThreadPoolExecutor(max_workers=10) as pool:
            outcomes = list(pool.map(do_checkout, range(10)))
        self.assertEqual(outcomes.count("OK"), 1)
        self.assertEqual(outcomes.count("REJECTED"), 9)


if __name__ == "__main__":
    unittest.main()
