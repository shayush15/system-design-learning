# Task Management System — Low-Level Design (LLD)

## 1. 45-Minute LLD Interview Flow
1. **Clarify Requirements & Edge Cases** (workflow rules, deep nested subtasks, cycle detection, concurrent edits, audit trail).
2. **Core Entities & Value Objects** (`User`, `Comment`, `ActivityEvent`, `Task`, `TaskList`, `TaskStatusWorkflow`, `TaskManager`).
3. **UML Class Diagram & Relationships**.
4. **Design Patterns** (State, Builder, Observer, Facade, Dependency Injection).
5. **Concurrency, Cycle Prevention & Extensibility**.

---

## 2. UML Class Diagram

```mermaid
classDiagram
    direction LR

    class TaskManager {
        -dict~str, TaskList~ _task_lists
        -dict~str, tuple~ _tasks_index
        -dict~str, User~ _users
        +ActivityLog activity_log
        +create_task(list_id, title, ...) Task
        +update_task(task_id, ..., expected_version) Task
        +add_subtask(parent_id, subtask_id)
        +transition_status(task_id, new_status, expected_version)
        +filter_tasks(list_id, status, assignee, priority, tag, due_before, query)
    }

    class TaskList {
        +str list_id
        +str name
        -dict~str, Task~ _tasks
        +add_task(Task)
        +get_task(str) Task
        +remove_task(str) Task
        +list_tasks() list~Task~
    }

    class Task {
        +str task_id
        +str title
        +str description
        +Priority priority
        +datetime due_date
        +User assignee
        +str parent_id
        +set~str~ tags
        +int version
        +RLock lock
        +has_incomplete_subtasks() bool
        +update(..., expected_version)
    }

    class TaskBuilder {
        +description(str) TaskBuilder
        +priority(Priority) TaskBuilder
        +due_date(datetime) TaskBuilder
        +assignee(User) TaskBuilder
        +tags(...) TaskBuilder
        +build() Task
    }

    class TaskStatusWorkflow {
        +transition(Task, TaskStatus, expected_version) tuple
    }

    class TaskState {
        <<interface>>
        +handle_transition(Task, TaskStatus) bool
    }

    class TodoState
    class InProgressState
    class DoneState

    class ActivityObserver {
        <<interface>>
        +on_event(ActivityEvent)
    }

    class ActivityLog {
        -list~ActivityEvent~ _events
        +on_event(ActivityEvent)
        +get_for_task(str) list~ActivityEvent~
    }

    class User {
        +str user_id
        +str name
        +str email
    }

    class Comment {
        +str comment_id
        +str message
        +User author
        +datetime created_at
    }

    TaskManager *-- TaskList : owns
    TaskList o-- Task : indexes O(1)
    TaskBuilder ..> Task : constructs
    Task --> User : assigned to
    Task o-- Task : subtasks
    Task *-- Comment : contains
    TaskStatusWorkflow ..> Task : validates & transitions
    TaskStatusWorkflow --> TaskState : delegates
    TaskState <|.. TodoState
    TaskState <|.. InProgressState
    TaskState <|.. DoneState
    TaskManager o-- ActivityObserver : notifies
    ActivityObserver <|.. ActivityLog
```

---

## 3. Design Patterns & Tradeoffs

1. **State Pattern (`TaskState` → `TodoState`, `InProgressState`, `DoneState`):**
   - Cleanly encapsulates valid transitions and state-specific guards (like blocking `TODO → DONE` or checking descendant subtasks before `IN_PROGRESS → DONE`).
   - **Tradeoff to mention:** For a tiny fixed graph with zero side effects, a `dict[TaskStatus, set[TaskStatus]]` transition map is simpler; State Pattern shines when workflows gain per-state behavior (e.g., `IN_REVIEW` requiring approvals, SLA timers, or hooks).
2. **Builder Pattern (`TaskBuilder`):** Handles optional fields (`description`, `priority`, `due_date`, `assignee`, `tags`) cleanly with fluent API.
3. **Observer Pattern (`ActivityObserver` → `ActivityLog`):** Decouples task mutations from audit logging, Slack/email notifications, and WebSocket broadcasts.
4. **Optimistic Concurrency Control (`Task.version` + `ConcurrencyError`):** Mirrors HTTP `ETag`/`If-Match` and Postgres `WHERE version = $expected`.
5. **Injectable Facade (`TaskManager`):** Avoids forced global Singleton state so unit tests stay fast and isolated.

---

## 4. Runnable Code Layout (`02.task-management-system/src/`)

| File | Responsibility |
| :--- | :--- |
| [`src/enums.py`](src/enums.py) | `TaskStatus`, `Priority`, `ActivityAction` |
| [`src/user.py`](src/user.py) | Immutable validated `User` dataclass |
| [`src/comment.py`](src/comment.py) | Immutable validated `Comment` dataclass |
| [`src/activity_log.py`](src/activity_log.py) | Append-only thread-safe `ActivityLog` observer |
| [`src/task.py`](src/task.py) | `Task`, `TaskBuilder`, `ConcurrencyError`, cycle-safe `has_incomplete_subtasks()` |
| [`src/workflow.py`](src/workflow.py) | State Pattern + `TaskStatusWorkflow` (lazy init avoids circular imports) |
| [`src/task_list.py`](src/task_list.py) | O(1) dict-backed thread-safe `TaskList` |
| [`src/task_manager.py`](src/task_manager.py) | Application service facade with cycle detection, filtering, and audit events |
| [`src/main.py`](src/main.py) | End-to-end simulation |
| [`src/test_task_manager.py`](src/test_task_manager.py) | Unit & concurrency `unittest` suite |

---

## 5. Concurrency Invariants & Edge Cases

1. **`RLock` per `Task`:** Allows `TaskStatusWorkflow.transition()` to hold `task.lock` while calling `task._set_status_internal()` and `check_version_locked()` without self-deadlock.
2. **Snapshot-based traversal (no multi-lock deadlocks):** `has_incomplete_subtasks()` and `_is_descendant()` copy `subtasks` lists under lock and traverse iteratively with a `visited` set — avoids both recursion-limit blowups and circular lock inversion.
3. **Cycle prevention:** `add_subtask(parent, subtask)` rejects self-links (`parent == subtask`) and ancestor-as-child links (`parent` inside `subtask`'s descendants).
4. **No observer callbacks under lock:** `TaskManager._emit()` snapshots `_observers` under lock and invokes `on_event()` outside the lock.
5. **Defensive copies on getters:** `task.subtasks`, `task.comments`, and `task_list.list_tasks()` return list copies so external callers cannot mutate locked internals.

### Edge Cases Covered
- Direct jump `TODO → DONE` → raises `ValueError`.
- `DONE → IN_PROGRESS` → raises `ValueError` (must reopen `DONE → TODO` first).
- Deep nested incomplete subtask (`Parent → Child → Grandchild`) → blocks parent completion.
- Stale concurrent edit with `expected_version` → raises `ConcurrencyError` (maps to HTTP `409 Conflict`).
- Duplicate tag casing (`"Postgres"` vs `"postgres"`) → normalized to lowercase set.

### Extensions to Discuss
- **Configurable workflows per project** (Jira custom boards using a stored transition graph + rule predicates).
- **Strategy Pattern for Filters/Specifications** (`AndFilter`, `StatusFilter`, `TagFilter`) if filter rules become deeply composable.
- **Soft delete + undo stack** via Command Pattern.
