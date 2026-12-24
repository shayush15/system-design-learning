# Notification System — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design a scalable notification platform delivering Email, SMS, Push, and In-App alerts across transactional (OTP, receipts) and marketing workloads.

**Clarifying questions:**
- Priority separation? → **Yes** (OTP/security alerts must never sit behind a 10M-message marketing blast!).
- At-least-once vs exactly-once? → At-least-once delivery with **idempotency keys** to prevent duplicate sends on worker retries.
- User preferences & quiet hours? → Check user opt-in/DND before dispatching.

---

## 2. Back-of-the-Envelope Capacity Estimation
Assume **50M DAU**, **500M notifications/day**:
- **Avg:** `~5,800/sec` | **Peak (promo burst 10×):** `~60,000/sec`.
- **Separate Kafka topics:** `notif.critical` (OTP), `notif.transactional`, `notif.bulk`.

---

## 3. High-Level Architecture
```mermaid
graph TD
    Caller[Order / Auth Services] -->|Outbox or POST /notify| API[Notification API]
    API -->|Validate + Dedupe + Check Prefs| DB[(PostgreSQL - Prefs & Logs)]
    API -->|Route by Priority| Kafka[Kafka Topics: Critical / Bulk]
    Kafka --> EmailW[Email Workers -> SendGrid]
    Kafka --> SmsW[SMS Workers -> Twilio]
    Kafka --> PushW[Push Workers -> FCM / APNs]
    EmailW -->|Exhausted Retries| DLQ[Dead Letter Queue]
```

---

## 4. Deep Dives & Failure Modes
1. **Priority Lane Isolation:** Dedicated consumer groups for `notif.critical` guarantee sub-second OTP delivery even during Black Friday email blasts.
2. **Idempotency & Deduplication:** Store `idempotency_key` in Redis/Postgres (`SET key 1 NX EX 86400`) before calling Twilio/SendGrid so Kafka rebalances never double-SMS a user.
3. **Provider Fallback + Circuit Breaker:** If Twilio fails with 5xx, circuit-break and fail over to secondary SMS provider (e.g., Vonage) or route to retry topic with exponential backoff + jitter → DLQ.
4. **React In-App Inbox:** SSE/WebSocket push for unread badge + cursor-paginated notification drawer with optimistic "Mark all read".
