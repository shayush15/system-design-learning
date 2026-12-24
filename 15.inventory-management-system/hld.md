# Inventory Management System — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions

Design a globally distributed, multi-warehouse **Inventory Management System (IMS)** powering an e-commerce platform (e.g., Amazon/Shopify scale) that tracks real-time stock across fulfillment centers, prevents overselling during flash sales, supports soft reservations during checkout, and triggers automated procurement alerts.

**Clarifying Questions & Answers:**
1. **Q: Are we designing for strict strong consistency (no overselling) or eventual consistency with backorders?**
   - **A:** Strong consistency on stock deduction (`available >= 0` invariant). Overselling physical goods causes costly cancellations and SLA penalties. Read/catalog availability badges can tolerate 1–2s eventual consistency via read replicas/cache, but checkout reservation/commit MUST be strongly consistent.
2. **Q: How does checkout hold inventory without permanently locking stock if a user abandons their cart?**
   - **A:** Two-phase inventory lifecycle: **Soft Reservation** (with a configurable TTL, e.g., 10 minutes) moves units from `available` to `reserved`. Upon payment success, a **Hard Commit** permanently deducts `reserved`. On payment failure, cancellation, or TTL expiry, units are **Released** back to `available`.
3. **Q: Can a single order be fulfilled from multiple warehouses (split shipment)?**
   - **A:** Yes, configurable via allocation policy: prefer single-warehouse fulfillment nearest the customer to minimize shipping cost, falling back to split-warehouse fulfillment when no single warehouse holds all SKUs.
4. **Q: What scale are we targeting (regular traffic vs. flash-sale spikes)?**
   - **A:** 10M DAU, 500K orders/day baseline, with 20x flash-sale bursts on hot SKUs (e.g., limited-edition sneaker drop).

---

## 2. Back-of-the-Envelope Capacity Estimation

- **Catalog & Warehouses:**
  - `10M` active SKUs across `50` regional warehouses -> `~50M` `(warehouse_id, sku_id)` stock rows (sparse: avg 5 warehouses per SKU).
- **Traffic (Reads vs. Writes):**
  - **Product Detail Page (Availability Reads):** 10M DAU * 20 views/day = `200M reads/day` -> **~2,300 QPS avg**, **~12,000 QPS peak** (5x).
  - **Checkout Reservations / Commits / Releases (Writes):** 500K orders/day * 4 state transitions (reserve, commit/release, restock, adjust) = `2M writes/day` -> **~25 QPS avg**, **~1,500 QPS peak** during flash sales (concentrated on hot SKUs).
- **Storage (5-Year Retention):**
  - `inventory_stock` (50M rows * 128 B) = `~6.4 GB` (fits in memory/SSD easily).
  - `reservations` (500K/day * 365 * 5 * 250 B) = `~228 GB` (partitioned by `created_at` month; active TTL rows < 50 MB).
  - `stock_ledger` (append-only audit log: 2M/day * 365 * 5 * 200 B) = `~730 GB` (cold-tiered to S3/Parquet after 90 days).
- **Redis Cache RAM (Availability Read Cache + Hot SKU Lua Counters):**
  - Top 20% hot SKUs (10M stock keys * 100 B) = `~1 GB` Redis RAM (easily fits on a 3-node Redis Cluster).

---

## 3. Requirements

### Functional Requirements
1. **Multi-Warehouse Stock Tracking:** Track `available`, `reserved`, and `reorder_threshold` per `(warehouse_id, sku_id)`.
2. **Soft Reservation with TTL:** Atomically reserve multi-SKU carts for `T` minutes; auto-expire stale reservations and reclaim stock.
3. **Hard Commit & Release:** Idempotently commit reserved stock on payment capture, or release on cancellation/failure.
4. **Allocation Strategy:** Prefer single-warehouse fulfillment; support split-warehouse fallback.
5. **Low-Stock Alerts:** Emit `LowStockEvent` to procurement/webhook consumers whenever `available <= reorder_threshold`.
6. **Immutable Audit Ledger:** Record every stock movement (`RESTOCK`, `RESERVE`, `COMMIT`, `RELEASE`, `EXPIRE`, `ADJUST`) for financial reconciliation.

### Non-Functional Requirements
- **Zero Oversell (Strong Consistency):** `available >= 0` and `reserved >= 0` enforced atomically at all times.
- **Idempotency:** Retries on `reserve`, `commit`, `release` with the same `Idempotency-Key` must never double-deduct.
- **Low Latency:** `p99 < 50ms` for availability reads; `p99 < 150ms` for multi-SKU reservation writes.
- **High Availability:** `99.99%` uptime for read path; `99.95%` for write path.
- **Deadlock-Free Concurrency:** Multi-SKU reservations must never deadlock under concurrent checkout requests.

---

## 4. High-Level Architecture

```mermaid
graph TD
    Client["Web / Mobile Client"] --> Gateway["API Gateway (Auth, Rate Limit)"]
    Gateway --> ReadSvc["Availability Read Service"]
    Gateway --> InvSvc["Inventory Command Service"]

    ReadSvc --> Redis["Redis Cluster (Availability Cache)"]
    ReadSvc --> PGReplica["Postgres Read Replica"]

    InvSvc --> PGPrimary["Postgres Primary (ACID + Row Locks / CAS)"]
    InvSvc --> Outbox["Transactional Outbox Table"]

    Sweep["TTL Reaper Worker (Cron / Delay Queue)"] --> InvSvc
    Outbox --> CDC["Debezium CDC / Relay"]
    CDC --> Kafka["Kafka Event Bus"]

    Kafka --> AlertSvc["Procurement Alert Consumer"]
    Kafka --> CacheSync["Cache Invalidator"]
    CacheSync --> Redis
    Kafka --> SSE["SSE Gateway (Live Stock Badges)"]
    SSE --> Client
```

### End-to-End Flows
1. **Checkout Soft Reservation:** Client sends `POST /v1/reservations` with `Idempotency-Key`. `Inventory Command Service` sorts `(warehouse_id, sku_id)` pairs deterministically, executes a single Postgres transaction updating `inventory_stock` (checking `available >= qty`), inserts `reservations` (`expires_at = now + 10m`) + `stock_ledger` + `outbox_events`, and returns `201 Created`.
2. **Payment Capture (Hard Commit):** Payment service calls `POST /v1/reservations/{id}/commit` with `Idempotency-Key`. Service transitions `ACTIVE -> COMMITTED`, decrements `reserved`, appends `COMMIT` ledger entry, and emits `LowStockEvent` to `outbox_events` if `available <= reorder_threshold`.
3. **TTL Expiration:** `TTL Reaper Worker` polls `reservations WHERE status = 'ACTIVE' AND expires_at <= NOW() FOR UPDATE SKIP LOCKED` in batches of 500, transitioning them to `EXPIRED` and atomically returning `reserved` back to `available`.

---

## 5. API Design

### Reserve Stock (Soft Hold)
- `POST /v1/reservations`
- Headers: `Idempotency-Key: <uuid>`, `Authorization: Bearer <jwt>`
```json
{
  "order_id": "ord_98765",
  "customer_region": "us-east",
  "ttl_seconds": 600,
  "allow_split": true,
  "items": [
    { "sku_id": "SKU-101", "quantity": 2 },
    { "sku_id": "SKU-202", "quantity": 1 }
  ]
}
```
- **201 Created:** Returns `reservation_id`, `expires_at`, and per-warehouse allocations.
- **409 Conflict:** `INSUFFICIENT_STOCK` with `{ "sku_id": "SKU-101", "requested": 2, "available": 1 }`.

### Commit / Release Reservation
- `POST /v1/reservations/{reservation_id}/commit` (Headers: `Idempotency-Key`)
- `POST /v1/reservations/{reservation_id}/release` (Headers: `Idempotency-Key`)

### Manual Stock Adjustment (Optimistic Locking)
- `PATCH /v1/warehouses/{warehouse_id}/stock/{sku_id}`
- Headers: `If-Match: "v42"` (ETag mapped to `version`)
- Body: `{ "delta": 50, "reason": "CYCLE_COUNT_RECONCILIATION" }`
- **412 Precondition Failed:** Returned if `version != 42` (stale admin read).

### Query Stock Ledger (Cursor Pagination)
- `GET /v1/skus/{sku_id}/ledger?warehouse_id=wh-east&cursor=eyJpZCI6MTAwMDB9&limit=50`

---

## 6. Database Schema & Indexes

```sql
-- Core Stock Table (Pessimistic + Optimistic support)
CREATE TABLE inventory_stock (
    warehouse_id      VARCHAR(32) NOT NULL,
    sku_id            VARCHAR(64) NOT NULL,
    available_qty     INT NOT NULL CHECK (available_qty >= 0),
    reserved_qty      INT NOT NULL CHECK (reserved_qty >= 0),
    reorder_threshold INT NOT NULL DEFAULT 10,
    version           BIGINT NOT NULL DEFAULT 1,
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (warehouse_id, sku_id)
);

-- Partial index for low-stock dashboard queries
CREATE INDEX idx_stock_low_alert
    ON inventory_stock (warehouse_id, sku_id)
    WHERE available_qty <= reorder_threshold;

-- Soft Reservations
CREATE TABLE reservations (
    reservation_id   UUID PRIMARY KEY,
    order_id         VARCHAR(64) NOT NULL,
    idempotency_key  VARCHAR(128) NOT NULL UNIQUE,
    status           VARCHAR(16) NOT NULL CHECK (status IN ('ACTIVE','COMMITTED','RELEASED','EXPIRED')),
    expires_at       TIMESTAMPTZ NOT NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Partial index for the TTL Reaper Worker (tiny index, only active holds!)
CREATE INDEX idx_reservations_active_expiry
    ON reservations (expires_at)
    WHERE status = 'ACTIVE';

-- Immutable Audit Ledger (Range-partitioned by created_at monthly)
CREATE TABLE stock_ledger (
    ledger_id        BIGSERIAL,
    warehouse_id     VARCHAR(32) NOT NULL,
    sku_id           VARCHAR(64) NOT NULL,
    reservation_id   UUID,
    movement_type    VARCHAR(16) NOT NULL,
    delta_available  INT NOT NULL,
    delta_reserved   INT NOT NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (ledger_id, created_at)
) PARTITION BY RANGE (created_at);
```

---

## 7. Deep Dives & Failure Modes

1. **Optimistic vs. Pessimistic Concurrency Control (and Deadlock Prevention):**
   - **Pessimistic (`SELECT ... FOR UPDATE`)** is ideal for high-contention flash-sale SKUs where optimistic retries would cause thundering-herd abort storms. To prevent deadlocks on multi-SKU carts, all transactions **sort `(warehouse_id, sku_id)` lexicographically** before acquiring row locks.
   - **Optimistic (CAS `WHERE version = :expected_version`)** is used for low-contention admin/warehouse cycle-count adjustments via HTTP `If-Match` ETags, avoiding long-lived locks during human review.
2. **Hot-SKU Contention Mitigation:**
   - If 50,000 users try to reserve the same sneaker SKU in 1 second, a single Postgres row lock becomes a serial bottleneck.
   - **Mitigation:** Shard hot SKU stock across `N` logical buckets (e.g., `SKU-101#0..#9`, each holding 10% of stock) or front hot SKUs with **Redis Lua atomic decrement** (`DECRBY` if `>= qty`) and async write-behind to Postgres, falling back to Postgres for normal SKUs.
3. **Dual-Write Elimination (Transactional Outbox + CDC):**
   - Never publish to Kafka directly inside a request handler after committing Postgres—if the process crashes between DB commit and Kafka publish, procurement alerts and cache invalidations are lost.
   - Instead, write `LowStockEvent` and `StockChangedEvent` into an `outbox_events` table in the **same ACID transaction**; Debezium tails the Postgres WAL to publish to Kafka with at-least-once delivery.
4. **TTL Reaper Scaling (`SKIP LOCKED` + Lazy Expiration):**
   - Multiple reaper workers run concurrently using `SELECT ... FROM reservations WHERE status = 'ACTIVE' AND expires_at <= NOW() LIMIT 500 FOR UPDATE SKIP LOCKED`, ensuring zero lock contention between workers.
   - Additionally, `commit_reservation` performs a **lazy expiry check** (`if now > reservation.expires_at`) so an expired hold can never be committed even if the reaper is lagging by a few seconds.
5. **React Frontend Architecture (Checkout Timer & Live Stock Badges):**
   - When `POST /v1/reservations` succeeds, the React checkout UI stores `expires_at` and renders a synchronized countdown timer (`useEffect` + server clock offset).
   - Product pages subscribe to an **SSE (Server-Sent Events)** stream for top-viewed SKUs; when `available_qty` drops to `<= 5`, the UI switches from `"In Stock"` to `"Only 3 left!"` without polling.

---

## 8. Observability & Tradeoffs

### Key Metrics & Alerts
- `inventory.reservation.oversell_violations` (Counter — **Page immediately if > 0**).
- `inventory.reservation.conflict_rate` (409 rate — spikes indicate bot traffic or flash sale).
- `inventory.ttl_reaper.lag_seconds` (Alert if `> 30s` — indicates reaper backlog).
- `inventory.db.lock_wait_ms` (`p99 > 50ms` — indicates hot-SKU row contention).

### Architectural Tradeoffs
| Decision | Chosen Approach | Alternative | Tradeoff |
| :--- | :--- | :--- | :--- |
| **Consistency Model** | Strong ACID (Postgres row locks + CAS) | Eventual consistency + compensating refunds | Slightly higher write latency (`~15ms`), but **zero oversell** and simpler customer UX. |
| **Hot SKU Contention** | Deterministic lock ordering + optional Redis Lua sharding | Unordered row locks or global queue | Deterministic ordering eliminates deadlocks; Redis sharding adds complexity only for flagged hot SKUs. |
| **Event Publishing** | Transactional Outbox + Debezium CDC | Direct Kafka publish in app code | Adds ~50ms async relay lag, but guarantees **zero lost low-stock alerts**. |
| **TTL Expiration** | `FOR UPDATE SKIP LOCKED` reaper + lazy check on commit | Redis keyspace notifications | Redis keyspace events are best-effort (dropped on failover); DB reaper is durable and auditable. |
