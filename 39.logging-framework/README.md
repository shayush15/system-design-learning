# 39. Logging Framework

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for a **Structured Logging Framework** featuring **Log Levels**, **Chain of Responsibility / Pluggable Sinks** (Console, Memory, File), **Formatter Strategy** (Text & JSON), and **Async Bounded Queue** (non-blocking producer-consumer).

## Contents
- [`hld.md`](hld.md), [`lld.md`](lld.md), `src/` (`enums.py`, `models.py`, `sinks.py`, `logger.py`, `main.py`, `test_logging.py`)

## Run Locally
```bash
cd "39.logging-framework/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
