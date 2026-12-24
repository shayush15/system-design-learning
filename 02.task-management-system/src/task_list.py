import threading
import uuid
from typing import Optional
from task import Task


class TaskList:
    """Thread-safe container backed by dict for O(1) lookup, add, and remove."""

    def __init__(self, name: str, list_id: Optional[str] = None):
        if not name or not name.strip():
            raise ValueError("TaskList name must be non-empty")
        self.list_id = list_id or f"lst_{uuid.uuid4().hex[:8]}"
        self.name = name.strip()
        self._tasks: dict[str, Task] = {}
        self.lock = threading.Lock()

    def add_task(self, task: Task) -> None:
        with self.lock:
            self._tasks[task.task_id] = task

    def get_task(self, task_id: str) -> Optional[Task]:
        with self.lock:
            return self._tasks.get(task_id)

    def remove_task(self, task_id: str) -> Optional[Task]:
        with self.lock:
            return self._tasks.pop(task_id, None)

    def list_tasks(self) -> list[Task]:
        with self.lock:
            return list(self._tasks.values())
