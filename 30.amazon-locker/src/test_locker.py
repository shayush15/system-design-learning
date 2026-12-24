import unittest
from datetime import datetime, timedelta, timezone
from enums import LockerSize
from models import Package
from service import LockerService


class TestLocker(unittest.TestCase):
    def test_smallest_fit_otp_lockout_and_expiry(self):
        svc = LockerService(hold_hours=24)
        svc.add_compartment("L1", LockerSize.LARGE)
        svc.add_compartment("M1", LockerSize.MEDIUM)

        t0 = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
        cid, otp = svc.deposit_package(Package("P1", LockerSize.SMALL), now=t0)
        self.assertEqual(cid, "M1")  # smallest compatible

        for _ in range(5):
            with self.assertRaises(ValueError):
                svc.pickup_package(cid, "000000", now=t0)
        with self.assertRaises(PermissionError):
            svc.pickup_package(cid, otp, now=t0)

        expired = svc.expire_unclaimed(now=t0 + timedelta(hours=25))
        self.assertEqual(expired, ["P1"])


if __name__ == "__main__":
    unittest.main()
