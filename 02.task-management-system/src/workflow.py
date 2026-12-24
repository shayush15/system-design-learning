from abc import ABC, abstractmethod
from typing import Optional
from enums import TaskStatus
from task import Task


class TaskState(ABC):
    """State Pattern: each concrete state owns its valid transitions and guards."""

    @abstractmethod
    def handle_transition(self, task: Task, new_status: TaskStatus) -> bool:
        """Returns True if status changed, False if it was a no-op."""


class TodoState(TaskState):
    def handle_transition(self, task: Task, new_status: TaskStatus) -> bool:
        if new_status == TaskStatus.TODO:
            return False
        if new_status == TaskStatus.DONE:
            raise ValueError("Cannot transition directly from TODO to DONE.")
        if new_status == TaskStatus.IN_PROGRESS:
            task._set_status_internal(TaskStatus.IN_PROGRESS)
            task.set_state(InProgressState())
            return True
        raise ValueError(f"Unsupported status transition: TODO -> {new_status.value}")


class InProgressState(TaskState):
    def handle_transition(self, task: Task, new_status: TaskStatus) -> bool:
        if new_status == TaskStatus.IN_PROGRESS:
            return False
        if new_status == TaskStatus.TODO:
            task._set_status_internal(TaskStatus.TODO)
            task.set_state(TodoState())
            return True
        if new_status == TaskStatus.DONE:
            if task.has_incomplete_subtasks():
                raise ValueError(
                    f"Cannot complete task '{task.title}'; one or more subtasks are not DONE."
                )
            task._set_status_internal(TaskStatus.DONE)
            task.set_state(DoneState())
            return True
        raise ValueError(f"Unsupported status transition: IN_PROGRESS -> {new_status.value}")


class DoneState(TaskState):
    def handle_transition(self, task: Task, new_status: TaskStatus) -> bool:
        if new_status == TaskStatus.DONE:
            return False
        if new_status == TaskStatus.TODO:
            task._set_status_internal(TaskStatus.TODO)
            task.set_state(TodoState())
            return True
        if new_status == TaskStatus.IN_PROGRESS:
            raise ValueError("Please reopen task (DONE -> TODO) before moving to IN_PROGRESS.")
        raise ValueError(f"Unsupported status transition: DONE -> {new_status.value}")


_STATE_BY_STATUS: dict[TaskStatus, type[TaskState]] = {
    TaskStatus.TODO: TodoState,
    TaskStatus.IN_PROGRESS: InProgressState,
    TaskStatus.DONE: DoneState,
}


class TaskStatusWorkflow:
    """Thread-safe workflow coordinator enforcing State Pattern + optional OCC version check."""

    @staticmethod
    def transition(
        task: Task,
        new_status: TaskStatus,
        expected_version: Optional[int] = None,
    ) -> tuple[TaskStatus, TaskStatus, bool]:
        with task.lock:
            task.check_version_locked(expected_version)
            old_status = task.status
            state = task.get_state()
            if state is None:
                state = _STATE_BY_STATUS[old_status]()
                task.set_state(state)
            changed = state.handle_transition(task, new_status)
            return old_status, task.status, changed
