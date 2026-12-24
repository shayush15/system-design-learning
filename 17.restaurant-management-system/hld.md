# Restaurant Management System — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design a multi-branch Restaurant POS, Table Reservation, and Kitchen Display System (KDS) supporting dine-in orders, reservations, kitchen prep tracking, and bill settlement.

**Clarifying questions:**
- Multi-restaurant SaaS? → **Yes** (partition/shard by `restaurant_id`).
- Reservation conflict rule? → No overlapping confirmed reservations on the same table (`[start, end)`).
- Offline POS resilience? → **Yes** (local edge POS caches menu & queues orders if Wi-Fi drops).

---

## 2. Back-of-the-Envelope Capacity Estimation
Assume **5,000 restaurants**, avg **150 orders/day/restaurant**:
- **Orders/day:** `750,000 orders/day` → `~9 avg / ~60 peak QPS` (lunch/dinner rush).
- **KDS WebSocket updates:** `~5 status events/order` → `~300 peak msg/sec` across all branches.
- **Storage/year:** `750K × 365 × 2 KB ≈ 550 GB/year` in PostgreSQL.

---

## 3. Requirements
- **Functional:** Table reservation with overlap prevention, menu availability toggle, order lifecycle (`PLACED → PREPARING → READY → SERVED → PAID`), live KDS updates, tax/tip/split billing.
- **Non-Functional:** Strong consistency (**CP**) on table reservations & payments, < 200 ms KDS push latency, offline-tolerant POS.

---

## 4. High-Level Architecture

```mermaid
graph TD
    POS[Waiter Tablet / POS - React] -->|REST + Idempotency-Key| GW[API Gateway]
    Guest[Guest Reservation Web] -->|REST| GW
    KDS[Kitchen Display Screen - React] <-->|WSS| WSGW[WebSocket Gateway]

    GW --> Service[Restaurant Service]
    Service -->|ACID + Outbox| DB[(PostgreSQL Primary)]
    Outbox[Outbox Relay] --> DB
    Outbox -->|OrderPlaced / Ready| PubSub[Redis Pub/Sub]
    PubSub --> WSGW
```

---

## 5. API Design
- `POST /api/v1/restaurants/{id}/reservations` — `{table_id, guest_name, start_time, end_time, party_size}`
- `POST /api/v1/restaurants/{id}/orders` — `{table_id, items: [{menu_item_id, qty}]}` (`Idempotency-Key`)
- `PATCH /api/v1/orders/{order_id}/status` — `{status: "PREPARING"}` (`If-Match: version`)
- `POST /api/v1/orders/{order_id}/pay` — `{tip_percent, split_count, payment_method}`

---

## 6. Database Schema & Indexes (PostgreSQL)
- `tables (id PK, restaurant_id, capacity, status)`
- `reservations (id PK, restaurant_id, table_id FK, party_size, time_range TSTZRANGE, status)`
  - **Exclusion Constraint:** `EXCLUDE USING gist (table_id WITH =, time_range WITH &&) WHERE (status = 'CONFIRMED')` — guarantees zero overlapping bookings at the DB level!
- `orders (id PK, restaurant_id, table_id FK, status, version, total_amount NUMERIC(10,2), created_at)`
- `order_items (id PK, order_id FK, menu_item_id FK, qty, unit_price NUMERIC(10,2))`

---

## 7. Deep Dives & Failure Modes
1. **DB-Enforced Reservation Exclusion:** Using Postgres `TSTZRANGE` + `GIST` exclusion constraint eliminates check-then-act reservation races completely.
2. **KDS Real-Time Sync + Outbox:** Order placement/status transitions write `outbox_events` in the same DB transaction; relay pushes to KDS WebSockets so kitchen tickets never get lost.
3. **React POS / KDS UX:** Optimistic ticket bump on KDS touchscreens with `If-Match` version check, offline IndexedDB queue for waiter tablets, and audio chime on new `OrderPlaced` events.

---

## 8. Observability & Tradeoffs

| Decision | Chosen | Alternative | Why |
| :--- | :--- | :--- | :--- |
| Overlap Guard | Postgres `EXCLUDE USING gist` | App-level mutex | Survives multi-pod scaling cleanly |
| KDS Updates | WebSockets + Outbox | Polling every 5s | Instant kitchen ticket visibility |
| Money Math | `NUMERIC(10,2)` / `Decimal` | `float` | Exact tax, tip, and penny-splitting |
