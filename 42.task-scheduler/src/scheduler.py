import heapq
import itertools
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Callable
from enums import JobStatus
from models import ScheduledJob


class TaskScheduler:
    """Thread-safe min-heap + Condition + ThreadPool task scheduler with retries."""

    def __init__(self, max_workers: int = 4, clock: Callable[[], float] = time.monotonic):
        self._clock = clock
        self._cv = threading.Condition()
        self._seq = itertools.count()
        self._heap: list[tuple[float, int, str]] = []
        self._jobs: dict[str, ScheduledJob] = {}
        self._pool = ThreadPoolExecutor(max_workers=max_workers)
        self._stopped = False
        self._dispatcher = threading.Thread(target=self._loop, daemon=True)
        self._dispatcher.start()

    def schedule_once(self, fn: Callable[[], None], delay_seconds: float = 0.0, max_retries: int = 2) -> str:
        job = ScheduledJob(fn=fn, next_run_at=self._clock() + max(0.0, delay_seconds), max_retries=max_retries)
        with self._cv:
            self._jobs[job.job_id] = job
            heapq.heappush(self._heap, (job.next_run_at, next(self._seq), job.job_id))
            self._cv.notify_all()
        return job.job_id

    def schedule_recurring(self, fn: Callable[[], None], interval_seconds: float) -> str:
        if interval_seconds <= 0:
            raise ValueError("interval_seconds must be > 0")
        job = ScheduledJob(fn=fn, next_run_at=self._clock() + interval_seconds, interval_seconds=interval_seconds)
        with self._cv:
            self._jobs[job.job_id] = job
            heapq.heappush(self._heap, (job.next_run_at, next(self._seq), job.job_id))
            self._cv.notify_all()
        return job.job_id

    def cancel(self, job_id: str) -> bool:
        with self._cv:
            job = self._jobs.get(job_id)
            if not job or job.status in (JobStatus.COMPLETED, JobStatus.CANCELLED):
                return False
            job.status = JobStatus.CANCELLED
            self._cv.notify_all()
            return True

    def _execute(self, job: ScheduledJob) -> None:
        try:
            job.fn()
            with self._cv:
                if job.status == JobStatus.CANCELLED:
                    return
                if job.interval_seconds is not None:
                    job.next_run_at = self._clock() + job.interval_seconds
                    heapq.heappush(self._heap, (job.next_run_at, next(self._seq), job.job_id))
                    self._cv.notify_all()
                else:
                    job.status = JobStatus.COMPLETED
        except Exception:
            with self._cv:
                if job.status == JobStatus.CANCELLED:
                    return
                job.attempts += 1
                if job.attempts <= job.max_retries:
                    job.next_run_at = self._clock() + (0.01 * (2 ** job.attempts))
                    heapq.heappush(self._heap, (job.next_run_at, next(self._seq), job.job_id))
                    self._cv.notify_all()
                else:
                    job.status = JobStatus.FAILED

    def _loop(self) -> None:
        while True:
            with self._cv:
                if self._stopped:
                    return
                while not self._heap and not self._stopped:
                    self._cv.wait()
                if self._stopped:
                    return
                run_at, _, job_id = self._heap[0]
                now = self._clock()
                if run_at > now:
                    self._cv.wait(timeout=run_at - now)
                    continue
                heapq.heappop(self._heap)
                job = self._jobs.get(job_id)
                if not job or job.status != JobStatus.SCHEDULED:
                    continue
            self._pool.submit(self._execute, job)

    def shutdown(self) -> None:
        with self._cv:
            self._stopped = True
            self._cv.notify_all()
        self._dispatcher.join(timeout=2.0)
        self._pool.shutdown(wait=True)
