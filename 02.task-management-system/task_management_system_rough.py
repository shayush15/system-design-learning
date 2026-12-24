"""
Cleaned-up archival scratchpad draft.
NOTE: The canonical, fully tested implementation lives in ./src/.
This file retains the original single-file rough draft with critical bugs fixed
(deadlock, super().__new__, Exception keyword arg, _initialized guard, PII scrubbed).
"""

from __future__ import annotations
from datetime import datetime, timezone
import threading
import uuid
from enum import Enum


class TaskStatus(Enum):
    TODO = "TODO"
    IN_PROGRESS = "IN_PROGRESS"
    DONE = "DONE"


class TaskType(Enum):
    TASK = "TASK"
    SUB_TASK = "SUB_TASK"


class Comment:
    def __init__(self, message: str):
        self.message = message
        self.time = datetime.now(timezone.utc)


class ActivityHistory:
    def __init__(self):
        self._lock = threading.Lock()
        self.activities: list[str] = []

    def log_activity(self, activity: str) -> None:
        with self._lock:
            self.activities.append(activity)


logger = ActivityHistory()


class User:
    def __init__(self, name: str, email: str):
        self.user_id = str(uuid.uuid4())
        self.name = name
        self.email = email


class Task:
    def __init__(self, task_type: TaskType = TaskType.TASK):
        self.task_id = str(uuid.uuid4())
        self.title = None
        self.description = None
        self.created_at = datetime.now(timezone.utc)
        self.assignee = None
        self.sub_task: list[Task] = []
        self.status = TaskStatus.TODO
        self.comment: list[str] = []
        self.task_type = task_type
        self.lock = threading.Lock()

    def add_title(self, title: str) -> Task:
        self.title = title
        return self

    def add_description(self, description: str) -> Task:
        self.description = description
        return self

    def add_assignee(self, assignee: User) -> Task:
        self.assignee = assignee
        return self

    def add_comment(self, comment: str) -> None:
        with self.lock:
            self.comment.append(comment)


class TaskStatusWorkflow:
    def start_progress(self, task: Task, user: User) -> None:
        with task.lock:
            if task.status == TaskStatus.IN_PROGRESS:
                raise ValueError("Task is already in progress")
            if task.status == TaskStatus.DONE:
                raise ValueError("Please reopen task to mark in progress")
            task.status = TaskStatus.IN_PROGRESS
        logger.log_activity(f"Task {task.title} started by {user.name} at {datetime.now(timezone.utc)}")

    def complete_task(self, task: Task, user: User) -> None:
        with task.lock:
            if task.status == TaskStatus.TODO:
                raise ValueError("Start task before marking as complete")
            if task.status == TaskStatus.DONE:
                raise ValueError("Task is already complete")
            for sub in task.sub_task:
                if sub.status != TaskStatus.DONE:
                    raise ValueError(f"Sub task {sub.title} is not finished")
            task.status = TaskStatus.DONE
        logger.log_activity(f"Task {task.title} completed by {user.name} at {datetime.now(timezone.utc)}")

    def reopen_task(self, task: Task, user: User) -> None:
        with task.lock:
            if task.status == TaskStatus.IN_PROGRESS:
                raise ValueError("Task is already in progress")
            if task.status == TaskStatus.TODO:
                raise ValueError("Task is already open")
            task.status = TaskStatus.TODO
        logger.log_activity(f"Task {task.title} reopened by {user.name} at {datetime.now(timezone.utc)}")


class TaskList:
    def __init__(self):
        self.task_list: dict[str, list[Task]] = {}

    def create_task_list(self, list_name: str) -> None:
        self.task_list[list_name] = []

    def add_task_to_list(self, list_name: str, task: Task) -> None:
        if list_name not in self.task_list:
            raise KeyError("List does not exist")
        self.task_list[list_name].append(task)


class TaskManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    instance = super().__new__(cls)
                    instance._initialized = False
                    cls._instance = instance
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self.task_lists = TaskList()
            self._initialized = True

    def create_task(self, title: str, description: str, assignee: User = None) -> Task:
        return Task().add_title(title).add_description(description).add_assignee(assignee)

    def assign_task(self, task: Task, assignee: User) -> Task:
        return task.add_assignee(assignee)

    def delete_task(self, task: Task) -> None:
        for list_name, tasks in self.task_lists.task_list.items():
            for existing in tasks:
                if existing.task_id == task.task_id:
                    self.task_lists.task_list[list_name].remove(existing)
                    return

    def get_task_by_assignee(self, user: User) -> list[Task]:
        return [
            t
            for tasks in self.task_lists.task_list.values()
            for t in tasks
            if t.assignee == user
        ]

    def get_task_by_status(self, status: TaskStatus) -> list[Task]:
        return [
            t
            for tasks in self.task_lists.task_list.values()
            for t in tasks
            if t.status == status
        ]

    def make_child_task(self, child_task: Task, parent_task: Task) -> None:
        child_task.task_type = TaskType.SUB_TASK
        parent_task.sub_task.append(child_task)


if __name__ == "__main__":
    user = User("Alice", "alice@example.com")
    task = Task().add_title("Title").add_description("Example description").add_assignee(user)
    print(f"Draft task created: {task.title} -> {task.assignee.email}")
