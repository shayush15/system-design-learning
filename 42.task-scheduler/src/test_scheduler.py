import threading
import time
import unittest
from enums import JobStatus
from scheduler import TaskScheduler


class TestTaskScheduler(unittest.TestCase):
    def test_one_shot_retry_and_cancel(self):
        sched = TaskScheduler(max_workers=2)
        done = threading.Event()
        attempts = {"count": 0}

        def flaky():
            attempts["count"] += 1
            if attempts["count"] < 2:
                raise RuntimeError("transient")
            done.set()

        jid = sched.schedule_once(flaky, delay_seconds=0.01, max_retries=2)
        self.assertTrue(done.wait(timeout=2.0))
        time.sleep(0.05)
        self.assertEqual(sched._jobs[jid].status, JobStatus.COMPLETED)

        cancelled_ran = []
        cid = sched.schedule_once(lambda: cancelled_ran.append(1), delay_seconds=0.2)
        self.assertTrue(sched.cancel(cid))
        time.sleep(0.05)
        self.assertEqual(cancelled_ran, [])
        sched.shutdown()


if __name__ == "__main__":
    unittest.main()
