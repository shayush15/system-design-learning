# 35. Meeting Scheduler

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for a **Meeting Room Scheduler** supporting interval conflict checks (`bisect` O(log N) lookup), capacity filtering, room selection Strategy, and attendee calendar notifications.

## Contents
- [`hld.md`](hld.md), [`lld.md`](lld.md), `src/` (`models.py`, `service.py`, `main.py`, `test_scheduler.py`)

## Run Locally
```bash
cd "35.meeting-scheduler/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
