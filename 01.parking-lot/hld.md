# Parking Lot System — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design a multi-lot, multi-floor parking management platform supporting automated entry/exit gates, spot allocation, dynamic pricing, payments, and live LED display boards.

**Clarifying questions to ask in the first 3 minutes:**
- Single garage or multi-lot SaaS chain? → **Multi-lot** (shard naturally by `lot_id`).
- Can smaller vehicles park in larger spots? → **Yes** (fallback: `MOTORCYCLE → COMPACT → LARGE`, `CAR → COMPACT → LARGE`, `ELECTRIC_CAR → ELECTRIC → COMPACT → LARGE`).
- Do we need offline resilience if a garage loses internet? → **Yes** (barriers must still open and issue tickets).
- Payment flow: pay at exit gate, pre-pay kiosk, or mobile app? → **All three** (requires idempotent checkout).
- Target SLOs? → Entry/exit p99 < **500 ms**, strong consistency on physical spot allocation (**CP**).

---

## 2. Back-of-the-Envelope Capacity Estimation
Assume a SaaS platform managing **1,000 parking lots**, avg **500 spots/lot** (`500,000` total spots), avg **4 turnovers/spot/day**:
- **Entries/day:** `500,000 × 4 = 2M entries/day` (same for exits = `4M` gate write events/day).
- **Average write QPS:** `4M / 86,400 ≈ 46 QPS` | **Peak (morning/evening rush 10×):** `~500 QPS`.
- **Read QPS (mobile availability + dashboard + board refreshes):** ~10× writes → `~500 avg / 5,000 peak QPS`.
- **Storage/year:** `2M tickets/day × 365 × ~1 KB (ticket + payment + audit) ≈ 730 GB/year` (easily fits on partitioned Postgres with hot 90-day partition + archived cold storage).
- **Redis memory:** `1,000 lots × 5 floors × 4 spot types = 20,000` counters → **< 5 MB**! Even caching active ticket lookups (`500k × 500 B ≈ 250 MB`) fits trivially on one small Redis shard.

> **Interview insight:** Explicitly showing that write QPS is ~500 peak proves you **don't** need Kafka + Cassandra + 20 microservices. A clean modular service + partitioned Postgres + Redis handles this easily, with real complexity concentrated in **concurrency, idempotency, dual-write consistency, and offline gate resilience**.

---

## 3. Requirements

### Functional Requirements
- Issue a ticket and assign the nearest compatible spot on entry.
- Calculate fees on exit using pluggable pricing strategies (hourly, daily, peak surge, lost ticket).
- Process payments idempotently via external gateways and release the spot only on verified success.
- Update LED display boards & mobile apps with real-time free spot counts per floor and spot type.
- Recover lost tickets via ANPR license plate lookup.

### Non-Functional Requirements
- **Strong Consistency (CP on booking):** Zero double-booking of physical spots and zero double-charging.
- **Low Latency:** Gate entry/exit p99 < 500 ms.
- **High Availability & Graceful Degradation:** Gates continue operating if Redis or analytics go down; offline edge controller syncs when WAN recovers.
- **Auditability & Observability:** Every ticket, payment, and gate actuation is traceable.

---

## 4. High-Level Architecture

```mermaid
graph TD
    Entry[Entry Gate Terminal + ANPR] -->|HTTPS / mTLS| GW[API Gateway]
    Exit[Exit Gate Terminal] -->|HTTPS + Idempotency-Key| GW
    Mobile[Driver Web / Mobile App] -->|HTTPS / WSS| GW

    GW --> Service[Parking Service Cluster - Stateless]

    subgraph Core Data Tier
        Service -->|ACID + Row Lock| DB[(PostgreSQL Primary<br/>Spots, Tickets, Payments, Outbox)]
        DB -.->|Async Repl| RO[(Postgres Read Replica)]
        Service -->|Fast Counters & Ticket Cache| Redis[(Redis Cluster)]
        Outbox[Outbox Relay Worker] -->|Poll / CDC| DB
        Outbox -->|Publish SpotChanged| Bus[Redis Pub/Sub or Kafka]
    end

    Service -->|Idempotent Charge| Pay[Payment Gateway<br/>Stripe / Razorpay / UPI]
    Bus -->|Push Vacancy Update| Display[LED Display Boards / SSE / WS]
    Entry -.->|WAN Down Fallback| Edge[Local Edge Agent + SQLite]
    Edge -.->|Sync on Reconnect| GW
```

### End-to-End Request Flows
1. **Entry Flow:**
   1. ANPR scans plate and sends `POST /api/v1/lots/{lot_id}/entry` with `Idempotency-Key`.
   2. Service opens a DB transaction and picks the nearest free compatible spot using **`SELECT ... FROM parking_spots WHERE lot_id = $1 AND spot_type = $2 AND is_free = true ORDER BY floor_number, distance_from_entry LIMIT 1 FOR UPDATE SKIP LOCKED`**.
   3. In the **same transaction**, mark `is_free = false`, insert `parking_tickets`, and insert an `outbox_events` row (`SpotOccupied`).
   4. Commit! Outbox relay decrements Redis counter and publishes vacancy update to display boards via Pub/Sub/WebSocket.
2. **Exit & Checkout Flow:**
   1. Driver scans ticket (or searches plate for lost ticket) → `POST /api/v1/lots/{lot_id}/exit` with `Idempotency-Key`.
   2. Service locks ticket row, verifies status is `ACTIVE`, transitions to `PAYING`, calculates fee (`Decimal`), commits briefly so we **never hold a DB lock during an external HTTP call**.
   3. Service calls Payment Gateway passing `Idempotency-Key`.
   4. On success, opens a short transaction: sets ticket `PAID`, inserts `payments`, sets `parking_spots.is_free = true`, writes `outbox_events` (`SpotFreed`). Opens barrier!
   5. On payment failure, reverts ticket to `ACTIVE` and keeps spot occupied.

---

## 5. API Design

### 1. Vehicle Entry
- `POST /api/v1/lots/{lot_id}/entry`
- Headers: `Idempotency-Key: <uuid>`
```json
{
  "gate_id": "entry_1",
  "license_plate": "KA-01-AB-1111",
  "vehicle_type": "CAR"
}
```
- `201 Created`:
```json
{
  "ticket_id": "tkt_89f73e",
  "spot_id": "F1-C1",
  "spot_type": "COMPACT",
  "floor_number": 1,
  "entry_time": "2026-12-23T13:00:00Z"
}
```
- Errors: `409 Conflict` (lot full or vehicle already parked), `422 Unprocessable Entity` (invalid payload).

### 2. Vehicle Exit & Checkout
- `POST /api/v1/lots/{lot_id}/exit`
- Headers: `Idempotency-Key: <uuid>`
```json
{
  "gate_id": "exit_1",
  "ticket_id": "tkt_89f73e",
  "payment_method": "UPI"
}
```
- `200 OK`:
```json
{
  "ticket_id": "tkt_89f73e",
  "fee": "15.00",
  "currency": "USD",
  "status": "PAID",
  "barrier_open": true
}
```
- Errors: `402 Payment Required` (gateway declined), `409 Conflict` (already paid / checkout in flight).

### 3. Lot Availability
- `GET /api/v1/lots/{lot_id}/availability` → Served from Redis (fallback to Postgres replica if Redis is down).

---

## 6. Database Schema (PostgreSQL)

### `parking_spots`
| Column | Type | Constraints / Indexes |
| :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` |
| `lot_id` | `VARCHAR(36)` | `NOT NULL` |
| `floor_number` | `INT` | `NOT NULL` |
| `spot_type` | `VARCHAR(20)` | `NOT NULL` (`MOTORCYCLE`, `COMPACT`, `LARGE`, `ELECTRIC`) |
| `distance_from_entry` | `INT` | `NOT NULL DEFAULT 0` |
| `is_free` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` |

- **Critical Partial Index:**
  `CREATE INDEX idx_free_spots ON parking_spots (lot_id, spot_type, floor_number, distance_from_entry) WHERE is_free = TRUE;`
  Makes finding the nearest free spot an ultra-fast index-only scan on only the *vacant* rows!

### `parking_tickets` (Partitioned by `entry_time` month)
| Column | Type | Constraints |
| :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` |
| `lot_id` | `VARCHAR(36)` | `NOT NULL` |
| `license_plate` | `VARCHAR(20)` | `NOT NULL` |
| `spot_id` | `VARCHAR(36)` | `FOREIGN KEY → parking_spots(id)` |
| `entry_time` | `TIMESTAMPTZ` | `NOT NULL` |
| `exit_time` | `TIMESTAMPTZ` | `NULL` |
| `status` | `VARCHAR(20)` | `ACTIVE`, `PAYING`, `PAID`, `LOST` |

- **Partial Unique Index:** `UNIQUE (lot_id, license_plate) WHERE status IN ('ACTIVE', 'PAYING')` — prevents duplicate active tickets for the same car at the DB level!

### `payments`
| Column | Type | Constraints |
| :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` |
| `ticket_id` | `VARCHAR(36)` | `FOREIGN KEY → parking_tickets(id)` |
| `amount` | `NUMERIC(10,2)` | `NOT NULL` |
| `method` | `VARCHAR(20)` | `NOT NULL` |
| `idempotency_key` | `VARCHAR(64)` | `UNIQUE NOT NULL` |
| `status` | `VARCHAR(20)` | `PENDING`, `SUCCESS`, `FAILED` |

### `outbox_events`
| Column | Type | Purpose |
| :--- | :--- | :--- |
| `id` | `BIGSERIAL` | `PRIMARY KEY` |
| `event_type` | `VARCHAR(40)` | `SpotOccupied`, `SpotFreed` |
| `payload` | `JSONB` | `{lot_id, floor_number, spot_type, delta}` |
| `published_at` | `TIMESTAMPTZ` | `NULL` until relay publishes |

---

## 7. Deep Dives & Failure Modes (Senior Differentiators)

### 1. Eliminating Contention on Simultaneous Entries
- Naive `SELECT ... FOR UPDATE` blocks all concurrent cars entering the same floor.
- **`FOR UPDATE SKIP LOCKED`** lets Thread A grab Spot #1 and Thread B immediately skip Spot #1 and grab Spot #2 in parallel — zero blocking, zero double-booking!
- For *multi-region* or ultra-high scale, shard Postgres by `lot_id` (a physical car only enters one lot, so single-lot ACID transactions never span shards!).

### 2. Dual-Write Consistency (Postgres ↔ Redis)
- Never update Postgres and then directly call `redis.decr()` inside the request handler — if Redis fails or pods crash mid-flight, counters drift permanently.
- **Fix:** Use the **Transactional Outbox** pattern above + a periodic 5-minute reconciliation job (`SELECT floor_number, spot_type, COUNT(*) ... WHERE is_free = true`) to auto-heal Redis counters.

### 3. Never Hold DB Locks Across External Payment Calls
- Marking ticket `ACTIVE → PAYING` in a quick commit, calling Stripe/UPI with `idempotency_key`, then settling `PAYING → PAID` prevents connection-pool exhaustion if the payment gateway stalls for 10 seconds.
- A background sweeper inspects tickets stuck in `PAYING` > 2 minutes, queries the gateway status API, and either completes or rolls back safely.

### 4. Offline Gate Resilience
- If WAN drops at a physical garage, a local edge agent (Raspberry Pi / gateway box with SQLite) continues issuing offline tickets from a pre-assigned spot range (or simply logs entry time and opens barrier in emergency mode) and reconciles via idempotent events once connectivity returns.

### 5. Pre-Booked Reservations & EV Charging Extensions
- Reservations add a `spot_reservations (spot_id, start_ts, end_ts)` table with a Postgres `EXCLUDE USING gist` range constraint to guarantee zero overlapping bookings.

---

## 8. Observability & Tradeoffs

**Key Metrics & Alerts:**
- Entry/exit p50/p95/p99 latency; error rate (`409` vs `5xx`).
- Gate failure / stuck `PAYING` tickets older than 2 min (page on-call!).
- Redis-vs-Postgres vacancy counter drift metric.
- Payment gateway success rate & timeout rate.

| Decision | Chosen | Alternative | Why |
| :--- | :--- | :--- | :--- |
| Primary DB | PostgreSQL | DynamoDB / MongoDB | Physical spot booking needs ACID + partial unique/lock indexes |
| Locking | `FOR UPDATE SKIP LOCKED` | Redis Redlock | Single source of truth in DB; avoids lock-lease expiry split-brain |
| Cache Sync | Transactional Outbox + reconciler | Direct dual-write | Prevents permanent counter drift on partial failure |
| Money Type | `NUMERIC(10,2)` / `Decimal` | `float` | Exact base-10 arithmetic (zero rounding drift) |
| Sharding Key | `lot_id` | `ticket_id` | All entry/exit queries are lot-local (no cross-shard transactions) |
