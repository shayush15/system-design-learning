# Distributed Task Scheduler — High-Level Design (HLD)

## 1. Problem Statement & Capacity
Design a distributed delayed & cron job scheduler (Temporal / Celery Beat / Cloud Scheduler) executing millions of scheduled jobs with at-least-once guarantees and bounded retries.
- **10M scheduled jobs/day**, **1K–10K executions/sec**.

## 2. High-Level Architecture
```mermaid
graph TD
    Client[API / Cron Config] --> DB[(PostgreSQL - Jobs & Leases)]
    Poller[Scheduler Pollers] -->|SELECT ... FOR UPDATE SKIP LOCKED| DB
    Poller -->|Enqueue Due Jobs| Kafka[Kafka / SQS]
    Kafka --> Workers[Stateless Worker Pool]
    Workers -->|Exhausted Retries| DLQ[Dead Letter Queue]
```

## 3. Deep Dives & Failure Modes
1. **Lock-Free Multi-Poller Leasing (`SKIP LOCKED`):** Multiple scheduler pods query `WHERE next_run_at <= NOW() AND status = 'SCHEDULED' ORDER BY next_run_at LIMIT 100 FOR UPDATE SKIP LOCKED`, set `lease_until = NOW() + 60s`, and push to workers — zero duplicate triggers!
2. **Worker Crash Recovery:** If a worker dies mid-job, `lease_until` expires and another poller reclaims the job.
3. **Exponential Backoff + Jitter + DLQ:** Failed jobs reschedule with `2^attempt * base + jitter` up to `max_retries`, then move to DLQ for alerting.
