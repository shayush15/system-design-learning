# Chapter 4: HLD Fundamentals & Building Blocks

A rapid revision sheet for the **Senior Full-Stack (Python + React, 7+ YOE)** High-Level Design round.

---

## 1. The 45-Minute HLD Interview Blueprint

| Time | Phase | What Senior Interviewers Look For |
| :--- | :--- | :--- |
| **0–5 min** | Clarify Scope | Ask crisp FR/NFR questions (scale, consistency vs availability, read:write ratio, latency SLO, multi-region?) |
| **5–10 min** | Back-of-the-Envelope | QPS (avg & peak), storage/year, cache RAM, bandwidth — drives *actual* architecture decisions |
| **10–15 min** | API & Data Model | Core REST/gRPC contracts, idempotency keys, pagination, DB schema + key indexes |
| **15–25 min** | High-Level Diagram | End-to-end write path & read path; keep it clean and boxed |
| **25–40 min** | Deep Dives (2–3) | Bottlenecks, race conditions, failure modes, hot keys, consistency, scaling, tradeoffs |
| **40–45 min** | Wrap-Up | Observability (metrics/SLOs/alerts), rollout/migration, future extensions |

---

## 2. Numbers Every Engineer Should Know

| Operation | Approximate Latency |
| :--- | :--- |
| L1 / RAM read | ~1 ns / ~100 ns |
| Redis / Memcached GET (same AZ) | ~0.5–1 ms |
| SSD random read | ~100 µs |
| Intra-AZ network round trip | ~0.5–1 ms |
| Postgres indexed query | ~2–10 ms |
| Cross-region network RTT | ~50–150 ms |

**Quick Formulas:**
- `1 day = 86,400 s` (use `10^5` for mental math)
- `1 million req/day ≈ 12 req/s` (`10M/day ≈ 120 QPS`, `100M/day ≈ 1,200 QPS`)
- `Peak QPS ≈ 3x–5x average QPS` (10x for flash sales / ticketing)
- `80/20 rule for cache`: cache the hot 20% of daily read dataset in RAM

---

## 3. Consistency Models (CAP & PACELC)

- **CAP Theorem:** Under a network **P**artition, choose **C**onsistency (reject/fail requests rather than serve stale/conflicting data) or **A**vailability (serve possibly stale data).
  - *CP examples:* Parking slot booking, bank ledger, inventory reservation.
  - *AP examples:* Social media feed, view counts, DNS, rate limiter (fail-open).
- **PACELC (more realistic than CAP):**
  - If **P**artition: choose **A** or **C**.
  - **E**lse (normal operation): choose **L**atency or **C**onsistency (sync vs async replication).
- **Useful middle grounds:**
  - **Read-your-writes consistency:** Route a user's reads to primary for a few seconds after their write (solves "I posted a comment and refreshed, it vanished!").
  - **Monotonic reads:** Pin a user to the same replica so time never appears to go backwards.

---

## 4. Storage, Indexing & Sharding

### SQL vs NoSQL Quick Guide
| Need | Best Fit |
| :--- | :--- |
| ACID transactions, joins, FKs, complex filters | **PostgreSQL / MySQL** |
| Sub-ms counters, TTL, leaderboards, pub/sub, locks | **Redis** |
| Massive KV scale, write-heavy time-series/events | **DynamoDB / Cassandra** |
| Full-text search, facets, fuzzy ranking | **Elasticsearch / OpenSearch** (or Postgres GIN for small/medium scale) |
| Blobs (images, videos, backups) | **S3 / Object Storage + CDN** |

### Indexing Essentials (Postgres)
- **B-Tree:** Default; great for `=`, `<`, `>`, `ORDER BY`, prefix `LIKE 'foo%'`.
- **Composite index `(a, b, c)`:** Leftmost-prefix rule! Put equality columns first, range/sort columns last.
- **Partial index:** `WHERE status = 'ACTIVE'` keeps hot-row indexes tiny and fast.
- **GIN index:** Inverted index for `JSONB`, arrays, and `tsvector` full-text search.

### Scaling Reads & Writes
1. **Vertical scaling + query tuning + connection pooling (PgBouncer)** — do this first!
2. **Read replicas** — scale read-heavy traffic (mind replication lag).
3. **Partitioning / Sharding** — split writes & storage by a high-cardinality shard key (e.g., `lot_id`, `org_id`, `user_id`).
   - Avoid hot shards (e.g., celebrity users, sequential timestamps).
   - Use **Consistent Hashing** with virtual nodes when nodes come/go to minimize key redistribution (`O(K/N)` keys moved instead of nearly all).

---

## 5. Caching Patterns & Failure Modes

| Pattern | How It Works | Tradeoff |
| :--- | :--- | :--- |
| **Cache-Aside (Lazy)** | App checks Redis → miss → reads DB → populates Redis | Best default; handles misses cleanly, risk of stale window |
| **Write-Through** | App writes Redis + DB together | Always fresh; higher write latency |
| **Write-Back (Behind)** | App writes Redis, async flush to DB | Ultra-fast writes; data-loss risk on crash |
| **Read-Through** | Cache library/proxy loads DB on miss | Clean app code; extra infra |

**Three Classic Cache Failures:**
1. **Stampede (Thundering Herd):** Hot key expires → 10k requests hit DB at once.
   - *Fix:* Single-flight / mutex lock on miss, probabilistic early expiration, or stale-while-revalidate.
2. **Penetration:** Queries for non-existent keys always miss cache and hammer DB.
   - *Fix:* Cache short-TTL `null` sentinels or add a **Bloom filter**.
3. **Avalanche:** Many keys share the same TTL and expire simultaneously.
   - *Fix:* Add random **jitter** to TTLs (`base_ttl + random(0, 10%)`).

---

## 6. Concurrency Control

| Mechanism | How | When to Use |
| :--- | :--- | :--- |
| **Pessimistic Lock** | `SELECT ... FOR UPDATE` (or `SKIP LOCKED` for queues) | High contention on same row (booking last spot, seat checkout) |
| **Optimistic Lock (OCC)** | `UPDATE t SET ..., version = version + 1 WHERE id = ? AND version = ?` | Low-to-medium contention (editing a Jira task, profile update) |
| **Atomic Redis / Lua** | Single-threaded Lua script executes check + mutate atomically | Rate limiters, counters, flash-sale stock decrement |
| **Distributed Lock** | `SET key token NX PX 5000` + Lua release checking `token` | Leader election, single-flight cron jobs. **Always pair with fencing tokens** on storage for true safety against GC pauses! |

---

## 7. Async Messaging, Reliability & Dual Writes

- **Queue (RabbitMQ / Celery / SQS):** Work distribution, retries, background jobs (emails, PDFs, webhooks).
- **Log / Stream (Kafka / Redpanda):** High-throughput ordered event stream, multiple independent consumers, replayability.
- **Transactional Outbox Pattern (Solving Dual Writes!):**
  - *Problem:* Writing to Postgres **and** publishing to Kafka/Redis in one request can partially fail (DB commits, broker fails → lost event).
  - *Solution:* Write domain row **and** an `outbox_events` row in the **same DB transaction**. A relay worker (polling or Debezium CDC) publishes to the broker and marks the row sent. Consumers must be **idempotent** (at-least-once delivery).
- **Idempotency Keys:** Clients send `Idempotency-Key: <uuid>` on mutating `POST`s (payments, bookings). Store `(key, request_hash, response)` uniquely in DB so retries return the original result without double-charging.
- **Resilience Trio:**
  - Bounded timeouts (never infinite waits)
  - Retries with **exponential backoff + jitter** (only on idempotent / transient failures)
  - **Circuit breaker** + **Dead Letter Queue (DLQ)** for poison messages

---

## 8. Real-Time Delivery

| Mechanism | Direction | Best For |
| :--- | :--- | :--- |
| **Short Polling** | Client → Server interval | Low-scale dashboards; simple but wasteful |
| **Long Polling** | Server holds request until event | Legacy fallback |
| **SSE (Server-Sent Events)** | Server → Client over HTTP | Live feeds, notifications, LLM token streaming (auto-reconnect, HTTP/2 friendly!) |
| **WebSockets** | Full duplex persistent TCP | Chat, collaborative editing, interactive game/board updates |

At scale, keep WebSocket gateways **stateless** — track `user_id/room_id → gateway_pod` in Redis and fan out messages via **Redis Pub/Sub** or Kafka.

---

## 9. Full-Stack / React Frontend HLD Checklist

Since you bring **7 years of Python + React**, briefly weaving in frontend architecture immediately distinguishes you:
- **API Design:** Cursor-based pagination (stable under inserts, O(1) seek) over offset pagination; `ETag` / `If-Match` for optimistic concurrency.
- **Client Caching & State:** Separate **server state** (TanStack Query / SWR: caching, deduping, background refetch, `stale-while-revalidate`) from **UI state** (local state / Zustand).
- **Optimistic UI:** Immediately reflect drag-and-drop / status changes locally; roll back cleanly on `409 Conflict` or `5xx` and toast/re-sync.
- **Rate Limit & Retry UX:** Respect `429` + `Retry-After` header with exponential backoff + jitter (never tight retry loops that cause a client-driven DDoS!).
- **Performance:** Debounce search inputs, abort stale fetches (`AbortController`), virtualize long lists (`react-window` / TanStack Virtual), code-split heavy routes.
- **Security:** `HttpOnly; Secure; SameSite` cookies for tokens (mitigates XSS theft), CSRF protection, strict Content-Security-Policy, never trust client-side validation or role checks.
