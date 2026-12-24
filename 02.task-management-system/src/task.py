from __future__ import annotations
import threading
import uuid
from datetime import datetime, timezone
from typing import Optional
from comment import Comment
from enums import Priority, TaskStatus
from user import User


class ConcurrencyError(RuntimeError):
    """Raised on optimistic concurrency control (version mismatch) conflicts."""


class Task:
    """Thread-safe Task domain entity supporting hierarchy, tags, comments, and OCC versioning."""

    def __init__(
        self,
        title: str,
        description: str = "",
        priority: Priority = Priority.MEDIUM,
        due_date: Optional[datetime] = None,
        assignee: Optional[User] = None,
        tags: Optional[set[str]] = None,
        task_id: Optional[str] = None,
    ):
        if not title or not title.strip():
            raise ValueError("Task title must be non-empty")
        self.task_id = task_id or f"tsk_{uuid.uuid4().hex[:8]}"
        self.title = title.strip()
        self.description = description
        self.priority = priority
        self.due_date = due_date
        self.assignee: Optional[User] = assignee
        self.parent_id: Optional[str] = None
        self.tags: set[str] = {t.strip().lower() for t in (tags or set()) if t.strip()}
        self.created_at = datetime.now(timezone.utc)
        self.updated_at = self.created_at
        self.version: int = 1  # Incremented on every mutation for optimistic locking.
        self._status: TaskStatus = TaskStatus.TODO
        self._state = None  # Managed lazily by TaskStatusWorkflow (avoids circular imports).
        self._subtasks: list[Task] = []
        self._comments: list[Comment] = []
        self.lock = threading.RLock()

    @property
    def status(self) -> TaskStatus:
        with self.lock:
            return self._status

    @property
    def subtasks(self) -> list[Task]:
        with self.lock:
            return list(self._subtasks)

    @property
    def comments(self) -> list[Comment]:
        with self.lock:
            return list(self._comments)

    def get_state(self):
        with self.lock:
            return self._state

    def set_state(self, state) -> None:
        with self.lock:
            self._state = state

    def _set_status_internal(self, new_status: TaskStatus) -> None:
        """Internal mutator called exclusively by TaskStatusWorkflow state objects."""
        with self.lock:
            self._status = new_status
            self._touch_locked()

    def _touch_locked(self) -> None:
        self.version += 1
        self.updated_at = datetime.now(timezone.utc)

    def check_version_locked(self, expected_version: Optional[int]) -> None:
        if expected_version is not None and self.version != expected_version:
            raise ConcurrencyError(
                f"Version conflict on task {self.task_id}: expected v{expected_version}, actual v{self.version}"
            )

    def update(
        self,
        title: Optional[str] = None,
        description: Optional[str] = None,
        priority: Optional[Priority] = None,
        due_date: Optional[datetime] = None,
        expected_version: Optional[int] = None,
    ) -> None:
        with self.lock:
            self.check_version_locked(expected_version)
            if title is not None:
                if not title.strip():
                    raise ValueError("Task title must be non-empty")
                self.title = title.strip()
            if description is not None:
                self.description = description
            if priority is not None:
                self.priority = priority
            if due_date is not None:
                self.due_date = due_date
            self._touch_locked()

    def set_assignee(self, user: Optional[User], expected_version: Optional[int] = None) -> None:
        with self.lock:
            self.check_version_locked(expected_version)
            self.assignee = user
            self._touch_locked()

    def add_tag(self, tag: str) -> None:
        normalized = tag.strip().lower()
        if not normalized:
            raise ValueError("Tag must be non-empty")
        with self.lock:
            if normalized not in self.tags:
                self.tags.add(normalized)
                self._touch_locked()

    def add_comment(self, comment: Comment) -> None:
        with self.lock:
            self._comments.append(comment)
            self._touch_locked()

    def add_subtask(self, subtask: Task) -> None:
        if subtask.task_id == self.task_id:
            raise ValueError("A task cannot be a subtask of itself")
        with self.lock:
            if any(s.task_id == subtask.task_id for s in self._subtasks):
                return
            self._subtasks.append(subtask)
            subtask.parent_id = self.task_id
            self._touch_locked()

    def has_incomplete_subtasks(self) -> bool:
        """Recursively checks descendant subtasks with cycle guard (safe snapshot)."""
        visited: set[str] = {self.task_id}
        stack = self.subtasks
        while stack:
            current = stack.pop()
            if current.task_id in visited:
                continue
            visited.add(current.task_id)
            if current.status != TaskStatus.DONE:
                return True
            stack.extend(current.subtasks)
        return False


class TaskBuilder:
    """Builder Pattern for constructing tasks with rich optional configuration."""

    def __init__(self, title: str):
        self._title = title
        self._description = ""
        self._priority = Priority.MEDIUM
        self._due_date: Optional[datetime] = None
        self._assignee: Optional[User] = None
        self._tags: set[str] = set()

    def description(self, text: str) -> TaskBuilder:
        self._description = text
        return self

    def priority(self, priority: Priority) -> TaskBuilder:
        self._priority = priority
        return self

    def due_date(self, dt: datetime) -> TaskBuilder:
        self._due_date = dt
        return self

    def assignee(self, user: User) -> TaskBuilder:
        self._assignee = user
        return self

    def tags(self, *tags: str) -> TaskBuilder:
        self._tags.update(tags)
        return self

    def build(self) -> Task:
        return Task(
            title=self._title,
            description=self._description,
            priority=self._priority,
            due_date=self._due_date,
            assignee=self._assignee,
            tags=self._tags,
        )
