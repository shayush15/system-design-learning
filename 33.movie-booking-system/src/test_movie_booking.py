import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from models import ShowSeat
from service import BookingService


class TestMovieBooking(unittest.TestCase):
    def test_hold_expiry_and_concurrent_seat_race(self):
        svc = BookingService(hold_minutes=10)
        svc.create_show("S1", [ShowSeat("A1", Decimal("12.00")), ShowSeat("A2", Decimal("12.00"))])
        t0 = datetime(2026, 1, 1, 18, 0, tzinfo=timezone.utc)

        # 10 users race for A1
        def race(i: int):
            try:
                return svc.hold_seats("S1", f"u{i}", ["A1"], now=t0)
            except ValueError:
                return None

        with ThreadPoolExecutor(max_workers=10) as pool:
            holds = [h for h in pool.map(race, range(10)) if h is not None]
        self.assertEqual(len(holds), 1)

        # After 11 minutes, hold expires and another user can book A1
        t_late = t0 + timedelta(minutes=11)
        with self.assertRaises(TimeoutError):
            svc.confirm_booking(holds[0].hold_id, holds[0].user_id, now=t_late)

        h2 = svc.hold_seats("S1", "winner", ["A1", "A2"], now=t_late)
        bkg = svc.confirm_booking(h2.hold_id, "winner", now=t_late)
        self.assertEqual(bkg.total_amount, Decimal("24.00"))


if __name__ == "__main__":
    unittest.main()
