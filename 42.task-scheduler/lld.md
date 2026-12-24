# Distributed Task Scheduler — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class TaskScheduler {
        -list _heap
        -Condition _cv
        -ThreadPoolExecutor _pool
        +schedule_once(fn, delay_s) str
        +schedule_recurring(fn, interval_s) str
        +cancel(job_id) bool
    }
```

## 2. Runnable Code Layout (`42.task-scheduler/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/scheduler.py`](src/scheduler.py), [`src/main.py`](src/main.py), [`src/test_scheduler.py`](src/test_scheduler.py)
