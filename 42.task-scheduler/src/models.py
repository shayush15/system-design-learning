import uuid
from dataclasses import dataclass, field
from typing import Callable
from enums import JobStatus


@dataclass
class ScheduledJob:
    fn: Callable[[], None]
    next_run_at: float
    interval_seconds: float | None = None
    max_retries: int = 2
    attempts: int = 0
    job_id: str = field(default_factory=lambda: f"job_{uuid.uuid4().hex[:8]}")
    status: JobStatus = JobStatus.SCHEDULED
