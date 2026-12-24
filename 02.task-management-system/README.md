# 02. Task Management System

High-Level Design (HLD), Low-Level Design (LLD), and runnable, thread-safe Python code for a production-grade **Task Management System** (Jira / Asana / Linear style).

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (capacity estimates, REST API + ETag OCC, Postgres schema + indexes, hierarchy options, real-time WebSocket sync, search, outbox notifications, React optimistic Kanban UX)
- [`lld.md`](lld.md) — Senior LLD guide (45-min flow, UML diagram, State vs transition-table tradeoff, cycle prevention, OCC versioning, edge cases)
- `src/` — Runnable, dependency-free Python 3.10+ implementation + unit/concurrency tests:
  - [`enums.py`](src/enums.py) — `TaskStatus`, `Priority`, `ActivityAction`
  - [`user.py`](src/user.py) — Immutable `User` dataclass
  - [`comment.py`](src/comment.py) — Immutable `Comment` dataclass
  - [`activity_log.py`](src/activity_log.py) — Thread-safe append-only `ActivityLog` observer
  - [`task.py`](src/task.py) — `Task`, `TaskBuilder`, `ConcurrencyError`, recursive cycle-safe `has_incomplete_subtasks()`
  - [`workflow.py`](src/workflow.py) — State Pattern (`TodoState`, `InProgressState`, `DoneState`) + `TaskStatusWorkflow`
  - [`task_list.py`](src/task_list.py) — O(1) dict-backed thread-safe `TaskList`
  - [`task_manager.py`](src/task_manager.py) — Injectable `TaskManager` service facade with cycle detection, filtering, and audit events
  - [`main.py`](src/main.py) — End-to-end simulation
  - [`test_task_manager.py`](src/test_task_manager.py) — `unittest` suite covering workflow guards, deep subtask cycles, OCC races, filters, and audit log

## Run Locally
```bash
cd "02.task-management-system/src"
python main.py
python -m unittest test_task_manager.py -v
```
