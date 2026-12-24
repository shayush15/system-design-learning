import unittest
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from enums import TripStatus
from models import Driver, GeoPoint
from service import RideHailingService


class TestRideHailing(unittest.TestCase):
    def test_concurrent_driver_match_never_double_books(self):
        svc = RideHailingService()
        svc.register_driver(Driver("D1", "Alex", GeoPoint(0.0, 0.0)))

        def req(i: int):
            try:
                return svc.request_ride(f"R{i}", GeoPoint(0.0, 0.0), GeoPoint(0.05, 0.0), Decimal("1.2"))
            except RuntimeError:
                return None

        with ThreadPoolExecutor(max_workers=8) as pool:
            trips = [t for t in pool.map(req, range(8)) if t is not None]
        self.assertEqual(len(trips), 1)
        svc.start_trip(trips[0].trip_id)
        done = svc.complete_trip(trips[0].trip_id)
        self.assertEqual(done.status, TripStatus.COMPLETED)
        self.assertTrue(svc._drivers["D1"].available)


if __name__ == "__main__":
    unittest.main()
