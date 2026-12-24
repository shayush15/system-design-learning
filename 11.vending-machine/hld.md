# High-Level Design: Smart Vending Machine Fleet

## 1. Problem Statement & Clarifying Questions

Design a smart vending machine controller and cloud fleet management backend supporting cash (coins/notes) and digital payments, real-time inventory tracking, and automated restocking alerts.

1. **Q: Does the machine operate offline if cellular connectivity drops?**
   **A:** Yes. Cash transactions and local rack dispensing run 100% locally on the embedded controller, buffering telemetry events in a local SQLite/WAL queue until connectivity resumes.
2. **Q: How do we prevent a customer from losing money if the machine cannot make exact change?**
   **A:** Before committing a dispense, the controller runs a non-mutating change-availability check against the cash box. If exact change cannot be formed, it aborts and refunds the full inserted amount.
3. **Q: What scale of fleet should the cloud backend support?**
   **A:** 50,000 connected vending machines across campuses, airports, and offices, each reporting telemetry and sales events.
4. **Q: How are digital/QR payments handled alongside cash?**
   **A:** Digital payments use a 2-phase authorize-then-capture flow with an `Idempotency-Key`; if the spiral motor fails to drop the item (IR beam sensor check), the authorization is voided.

---

## 2. Back-of-the-Envelope Capacity Estimation

- **Fleet Size:** 50,000 machines, average 20 racks/machine (1M total racks).
- **Transactions:** 40 purchases/machine/day = `2,000,000` purchases/day (`~23 avg QPS`, `~120 peak QPS`).
- **Telemetry Heartbeats:** 1 heartbeat/minute/machine = `50,000 / 60 ≈ 833 QPS`.
- **Storage per Year:**
  - Sales event ≈ 400 B -> `2M * 365 * 400 B ≈ 292 GB/year`.
  - Telemetry (aggregated 5-min rollups in TimescaleDB/ClickHouse) -> `~1.5 TB/year`.
- **Redis RAM:**
  - 50K machine status + rack stock cache (`~4 KB` each) ≈ `200 MB`.

---

## 3. Requirements

### Functional
- Accept coins/notes, track inserted balance, select rack code (e.g., `A1`, `B2`).
- Compute and dispense exact change; roll back/refund if exact change is unavailable.
- Track rack stock; transition to `OutOfStock` when all racks are empty; support admin restock.
- Emit low-stock & cash-box-full alerts to fleet backend.

### Non-Functional
- **Consistency:** Local hardware state serialized with mutual exclusion (`RLock`) so simultaneous button presses cannot double-dispense.
- **Fault Tolerance:** Motor/IR-sensor failure triggers automatic refund and marks the specific rack jammed without bricking other racks.
- **Observability:** Real-time fleet health dashboard with restock route optimization.

---

## 4. High-Level Architecture

```mermaid
graph TD
    Machine["Vending Machine Controller (State Machine + Local WAL)"] -->|MQTT / TLS| Broker["IoT MQTT Broker"]
    Broker --> Ingest["Telemetry & Sales Ingest Service"]
    Ingest --> Postgres["PostgreSQL (Fleet, Racks, Sales Ledger)"]
    Ingest --> Redis["Redis (Live Machine State & Stock)"]
    Ingest --> Kafka["Kafka (Low-Stock & Fault Events)"]
    Kafka --> Restock["Restock Route Planner"]
    AdminUI["React Fleet Ops Dashboard"] -->|REST + SSE| API["Fleet API Service"]
    API --> Postgres
    API --> Redis
```

---

## 5. API Design

### `POST /v1/machines/{machine_id}/sales`
Headers: `Idempotency-Key: <uuid>`
```json
{
  "rack_code": "A1",
  "payment_method": "CASH",
  "inserted_amount": "50.00",
  "change_returned": "15.00",
  "occurred_at": "2026-12-23T10:15:00Z"
}
```

### `PATCH /v1/machines/{machine_id}/racks/{rack_code}/restock`
Headers: `If-Match: "<etag>"`
```json
{
  "added_quantity": 10,
  "operator_id": "op_42"
}
```

### `GET /v1/machines?status=LOW_STOCK&cursor=<opaque>&limit=50`
Cursor-paginated fleet query for dispatchers.

---

## 6. Database Schema & Indexes

```sql
CREATE TABLE machines (
    machine_id      VARCHAR(64) PRIMARY KEY,
    location        TEXT NOT NULL,
    status          VARCHAR(24) NOT NULL, -- ONLINE, OUT_OF_STOCK, MAINTENANCE
    last_heartbeat  TIMESTAMPTZ NOT NULL
);

CREATE TABLE machine_racks (
    machine_id      VARCHAR(64) REFERENCES machines(machine_id),
    rack_code       VARCHAR(8) NOT NULL,
    product_id      VARCHAR(64) NOT NULL,
    price           NUMERIC(10, 2) NOT NULL,
    quantity        INT NOT NULL CHECK (quantity >= 0),
    capacity        INT NOT NULL,
    PRIMARY KEY (machine_id, rack_code)
);

CREATE INDEX idx_racks_low_stock
    ON machine_racks (machine_id)
    WHERE quantity <= 2;

CREATE TABLE sales_events (
    sale_id         UUID PRIMARY KEY,
    idempotency_key VARCHAR(128) NOT NULL UNIQUE,
    machine_id      VARCHAR(64) NOT NULL,
    rack_code       VARCHAR(8) NOT NULL,
    amount          NUMERIC(10, 2) NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

## 7. Deep Dives & Failure Modes

1. **Bounded Change-Making & Rollback:**
   Greedy change works for standard currency sets (`100, 50, 20, 10, 5, 1`), but bounded coin counts can break greedy (e.g., making `30` with `{20: 1, 10: 1}` vs `{20: 1, 15: 2}` or when a `10` coin is missing and only `5`s exist). Using bounded DFS/backtracking with memoization on small coin counts guarantees finding valid change if one exists, and rolling back cleanly if not.
2. **Spiral Jam / Empty Drop (IR Sensor Verification):**
   If the spiral turns but the infrared drop sensor does not trigger, the machine refunds the user's cash/voids the digital hold and marks that rack `JAMMED` while keeping other racks operational.
3. **React Fleet Ops UI:**
   Uses optimistic UI updates when scheduling restock runs, backed by `If-Match` ETags to prevent two route planners from assigning the same machine twice.

---

## 8. Observability & Tradeoffs

- **Metrics:** `vending_purchase_success_rate`, `vending_insufficient_change_rate`, `vending_rack_jam_count`, `mqtt_offline_machines`.
- **Alerts:** Page ops if > 5% of machines in a region report offline or if `insufficient_change_rate > 2%`.

| Decision | Chosen | Alternative | Tradeoff |
|---|---|---|---|
| Local vs Cloud Auth for Cash | Local State Machine + Async Sync | Synchronous Cloud Call | Works 100% offline in basements/subways; eventual fleet view |
| Change Algorithm | Bounded Backtracking (Dry-Run) | Pure Greedy | Handles depleted coin tubes accurately without false negatives |
