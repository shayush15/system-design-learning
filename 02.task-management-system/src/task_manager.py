import threading
from datetime import datetime
from typing import Optional
from activity_log import ActivityEvent, ActivityLog, ActivityObserver
from comment import Comment
from enums import ActivityAction, Priority, TaskStatus
from task import Task, TaskBuilder
from task_list import TaskList
from user import User
from workflow import TaskStatusWorkflow


class TaskManager:
    """Testable application service facade for projects, tasks, workflows, and audit trail.

    Prefer dependency injection over a forced mutable Singleton so tests run cleanly
    in isolation without shared global state.
    """

    def __init__(self, activity_log: Optional[ActivityLog] = None):
        self._lock = threading.Lock()
        self._task_lists: dict[str, TaskList] = {}
        self._tasks_index: dict[str, tuple[str, Task]] = {}  # task_id -> (list_id, Task)
        self._users: dict[str, User] = {}
        self.activity_log = activity_log or ActivityLog()
        self._observers: list[ActivityObserver] = [self.activity_log]

    def add_observer(self, observer: ActivityObserver) -> None:
        with self._lock:
            self._observers.append(observer)

    def _emit(
        self,
        task_id: str,
        action: ActivityAction,
        details: str,
        actor: Optional[User] = None,
    ) -> None:
        event = ActivityEvent(task_id=task_id, action=action, details=details, actor=actor)
        with self._lock:
            observers = list(self._observers)
        for observer in observers:
            observer.on_event(event)

    def register_user(self, name: str, email: str) -> User:
        user = User(name=name, email=email)
        with self._lock:
            self._users[user.user_id] = user
        return user

    def create_task_list(self, name: str) -> TaskList:
        t_list = TaskList(name)
        with self._lock:
            self._task_lists[t_list.list_id] = t_list
        return t_list

    def _get_list(self, list_id: str) -> TaskList:
        with self._lock:
            t_list = self._task_lists.get(list_id)
        if not t_list:
            raise ValueError(f"TaskList not found: {list_id}")
        return t_list

    def _get_task(self, task_id: str) -> Task:
        with self._lock:
            entry = self._tasks_index.get(task_id)
        if not entry:
            raise ValueError(f"Task not found: {task_id}")
        return entry[1]

    def create_task(
        self,
        list_id: str,
        title: str,
        description: str = "",
        priority: Priority = Priority.MEDIUM,
        due_date: Optional[datetime] = None,
        assignee: Optional[User] = None,
        tags: Optional[list[str]] = None,
        actor: Optional[User] = None,
    ) -> Task:
        t_list = self._get_list(list_id)
        builder = (
            TaskBuilder(title)
            .description(description)
            .priority(priority)
        )
        if due_date is not None:
            builder.due_date(due_date)
        if assignee is not None:
            builder.assignee(assignee)
        if tags:
            builder.tags(*tags)
        task = builder.build()

        t_list.add_task(task)
        with self._lock:
            self._tasks_index[task.task_id] = (list_id, task)
        self._emit(task.task_id, ActivityAction.CREATED, f"Created '{task.title}'", actor)
        return task

    def update_task(
        self,
        task_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        priority: Optional[Priority] = None,
        due_date: Optional[datetime] = None,
        expected_version: Optional[int] = None,
        actor: Optional[User] = None,
    ) -> Task:
        task = self._get_task(task_id)
        task.update(
            title=title,
            description=description,
            priority=priority,
            due_date=due_date,
            expected_version=expected_version,
        )
        self._emit(task.task_id, ActivityAction.UPDATED, f"Updated '{task.title}' (v{task.version})", actor)
        return task

    def delete_task(self, task_id: str, actor: Optional[User] = None) -> None:
        with self._lock:
            entry = self._tasks_index.pop(task_id, None)
            if not entry:
                raise ValueError(f"Task not found: {task_id}")
            list_id, task = entry
            t_list = self._task_lists.get(list_id)
        if t_list:
            t_list.remove_task(task_id)
        self._emit(task_id, ActivityAction.DELETED, f"Deleted '{task.title}'", actor)

    def assign_task(
        self,
        task_id: str,
        assignee: Optional[User],
        expected_version: Optional[int] = None,
        actor: Optional[User] = None,
    ) -> None:
        task = self._get_task(task_id)
        task.set_assignee(assignee, expected_version=expected_version)
        target = assignee.name if assignee else "Unassigned"
        self._emit(task_id, ActivityAction.ASSIGNED, f"Assigned to {target}", actor)

    def _is_descendant(self, root: Task, candidate_id: str) -> bool:
        visited: set[str] = set()
        stack = root.subtasks
        while stack:
            current = stack.pop()
            if current.task_id == candidate_id:
                return True
            if current.task_id in visited:
                continue
            visited.add(current.task_id)
            stack.extend(current.subtasks)
        return False

    def add_subtask(
        self,
        parent_task_id: str,
        subtask_id: str,
        actor: Optional[User] = None,
    ) -> None:
        if parent_task_id == subtask_id:
            raise ValueError("A task cannot be a subtask of itself")
        parent = self._get_task(parent_task_id)
        subtask = self._get_task(subtask_id)

        # Prevent cycles: subtask cannot already be an ancestor of parent.
        if self._is_descendant(subtask, parent.task_id):
            raise ValueError(
                f"Cycle detected: cannot attach '{subtask.title}' under '{parent.title}'"
            )
        parent.add_subtask(subtask)
        self._emit(
            parent_task_id,
            ActivityAction.SUBTASK_ADDED,
            f"Added subtask '{subtask.title}' ({subtask_id})",
            actor,
        )

    def add_tag(self, task_id: str, tag: str, actor: Optional[User] = None) -> None:
        task = self._get_task(task_id)
        task.add_tag(tag)
        self._emit(task_id, ActivityAction.TAG_ADDED, f"Added tag '{tag.strip().lower()}'", actor)

    def add_comment(self, task_id: str, message: str, author: User) -> Comment:
        task = self._get_task(task_id)
        comment = Comment(message=message, author=author)
        task.add_comment(comment)
        self._emit(task_id, ActivityAction.COMMENT_ADDED, f"{author.name}: {message}", author)
        return comment

    def transition_status(
        self,
        task_id: str,
        new_status: TaskStatus,
        expected_version: Optional[int] = None,
        actor: Optional[User] = None,
    ) -> TaskStatus:
        task = self._get_task(task_id)
        old_status, updated_status, changed = TaskStatusWorkflow.transition(
            task, new_status, expected_version=expected_version
        )
        if changed:
            self._emit(
                task_id,
                ActivityAction.STATUS_CHANGED,
                f"{old_status.value} -> {updated_status.value} (v{task.version})",
                actor,
            )
        return updated_status

    def filter_tasks(
        self,
        list_id: str,
        status: Optional[TaskStatus] = None,
        assignee: Optional[User] = None,
        priority: Optional[Priority] = None,
        tag: Optional[str] = None,
        due_before: Optional[datetime] = None,
        query: Optional[str] = None,
    ) -> list[Task]:
        t_list = self._get_list(list_id)
        results = t_list.list_tasks()
        if status is not None:
            results = [t for t in results if t.status == status]
        if assignee is not None:
            results = [t for t in results if t.assignee == assignee]
        if priority is not None:
            results = [t for t in results if t.priority == priority]
        if tag is not None:
            normalized_tag = tag.strip().lower()
            results = [t for t in results if normalized_tag in t.tags]
        if due_before is not None:
            results = [t for t in results if t.due_date is not None and t.due_date <= due_before]
        if query:
            q = query.strip().lower()
            results = [
                t for t in results
                if q in t.title.lower() or q in t.description.lower()
            ]
        return results

    def get_activity_history(self, task_id: str) -> list:
        return self.activity_log.get_for_task(task_id)
