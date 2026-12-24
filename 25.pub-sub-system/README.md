# 25. Pub-Sub System

High-Level Design (HLD), Low-Level Design (LLD), and runnable, thread-safe Python code for an **In-Memory & Distributed Pub-Sub System** supporting Topics, Partitioned Consumer Groups, Async ThreadPool dispatch, bounded per-subscriber queues (backpressure), and DLQ handling.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (Kafka vs Redis Pub/Sub vs RabbitMQ, partitioned logs, consumer group offsets, backpressure, DLQ)
- [`lld.md`](lld.md) — Senior LLD guide (UML diagram, Broker/Topic/Subscriber, `ThreadPoolExecutor` fan-out, snapshot-outside-lock)
- `src/` — Runnable Python 3.10+ implementation + tests (`models.py`, `broker.py`, `main.py`, `test_pubsub.py`)

## Run Locally
```bash
cd "25.pub-sub-system/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
