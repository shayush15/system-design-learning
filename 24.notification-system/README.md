# 24. Notification System

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for a **Multi-Channel Notification System** supporting Email, SMS, Push, and In-App channels with **User Preferences**, **Idempotent Deduplication**, **Retry + Dead Letter Queue (DLQ)**, and **Decorator logging/retry wrappers**.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (capacity math, Kafka priority queues, user opt-out/rate-limit, exponential backoff + DLQ, Transactional Outbox)
- [`lld.md`](lld.md) — Senior LLD guide (UML diagram, Factory + Registry, Decorator retry, Strategy channels, DLQ)
- `src/` — Runnable Python 3.10+ implementation + tests (`enums.py`, `models.py`, `channels.py`, `service.py`, `main.py`, `test_notification.py`)

## Run Locally
```bash
cd "24.notification-system/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
