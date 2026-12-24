import threading
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from enums import ActivityAction
from user import User


@dataclass(frozen=True)
class ActivityEvent:
    task_id: str
    action: ActivityAction
    details: str
    actor: Optional[User] = None
    event_id: str = field(default_factory=lambda: f"evt_{uuid.uuid4().hex[:10]}")
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class ActivityObserver(ABC):
    @abstractmethod
    def on_event(self, event: ActivityEvent) -> None:
        pass


class ActivityLog(ActivityObserver):
    """Thread-safe append-only audit log for task lifecycle events."""

    def __init__(self):
        self._lock = threading.Lock()
        self._events: list[ActivityEvent] = []

    def on_event(self, event: ActivityEvent) -> None:
        with self._lock:
            self._events.append(event)

    def get_for_task(self, task_id: str) -> list[ActivityEvent]:
        with self._lock:
            return [e for e in self._events if e.task_id == task_id]

    def all_events(self) -> list[ActivityEvent]:
        with self._lock:
            return list(self._events)
