import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from enums import VehicleType
from models import Vehicle
from service import CarRentalService


class TestCarRental(unittest.TestCase):
    def test_overlap_and_concurrent_booking(self):
        svc = CarRentalService()
        svc.add_vehicle(Vehicle("V1", "RAV4", VehicleType.SUV, Decimal("60.00")))
        t0 = datetime(2026, 6, 1, 10, 0, tzinfo=timezone.utc)
        t1 = t0 + timedelta(days=2)

        def try_book(i: int):
            try:
                return svc.reserve(f"u{i}", "V1", t0, t1)
            except ValueError:
                return None

        with ThreadPoolExecutor(max_workers=8) as pool:
            res = [r for r in pool.map(try_book, range(8)) if r is not None]
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0].total_cost, Decimal("120.00"))


if __name__ == "__main__":
    unittest.main()
