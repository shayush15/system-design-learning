import unittest
from datetime import datetime, timedelta, timezone
from service import MeetingScheduler


class TestMeetingScheduler(unittest.TestCase):
    def test_best_fit_conflict_and_cancel(self):
        sched = MeetingScheduler()
        sched.add_room("S", 3)
        sched.add_room("L", 10)
        t0 = datetime(2026, 3, 1, 9, 0, tzinfo=timezone.utc)
        t1 = t0 + timedelta(hours=1)

        m1 = sched.schedule("Sync", "A", ["B"], t0, t1)
        self.assertEqual(m1.room_id, "S")
        m2 = sched.schedule("Sync2", "C", ["D"], t0, t1)
        self.assertEqual(m2.room_id, "L")
        with self.assertRaises(RuntimeError):
            sched.schedule("Sync3", "E", ["F"], t0, t1)

        sched.cancel_meeting(m1.meeting_id)
        m3 = sched.schedule("Sync3", "E", ["F"], t0, t1)
        self.assertEqual(m3.room_id, "S")


if __name__ == "__main__":
    unittest.main()
