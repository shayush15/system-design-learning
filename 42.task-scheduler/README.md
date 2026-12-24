# 42. Distributed Task Scheduler

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for a **Task Scheduler** supporting one-shot delayed tasks, recurring interval tasks, **PriorityQueue (min-heap by `next_run_at`)**, **ThreadPoolExecutor** workers, and automatic retries with backoff.

## Contents
- [`hld.md`](hld.md), [`lld.md`](lld.md), `src/` (`enums.py`, `models.py`, `scheduler.py`, `main.py`, `test_scheduler.py`)

## Run Locally
```bash
cd "42.task-scheduler/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
