# Logging Framework — High-Level Design (HLD)

## 1. Problem Statement & Deep Dives
Design an application logging library & centralized log pipeline (ELK / Loki / Datadog) that never blocks request threads under disk/network stalls.
- **Async Ring Buffer / Bounded Queue:** App threads push structured JSON logs to a bounded memory queue (`drop_oldest` or `drop_debug` on full) while a background flush thread batches writes to stdout/FluentBit.
- **Correlation IDs (`trace_id` / `request_id`):** Propagate via `contextvars` in Python asyncio/FastAPI so every microservice log line joins cleanly.
- **PII Redaction:** Filter secrets/tokens at the Formatter layer before logs leave the process.
