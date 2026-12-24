# High-Level Design: Smart Elevator System

## 1. Problem Statement & Clarifying Questions

Design a multi-elevator dispatch and telemetry platform for a high-rise building (e.g., 50 floors, 8 elevator shafts) with optional destination-dispatch kiosks and cloud predictive maintenance.

1. **Q: Where does the real-time scheduling loop run—in the cloud or on-premise?**
   **A:** On-premise local Edge Controller (PLC/industrial Linux cluster in the building's machine room) for sub-20 ms deterministic dispatch even if internet drops; telemetry streams asynchronously to the cloud.
2. **Q: Are we supporting traditional Up/Down hall buttons or Destination Dispatch (enter target floor at lobby)?**
   **A:** Both—external hall requests (`floor, direction`) and internal car requests (`target_floor`) feed into the same `ElevatorDispatcher`.
3. **Q: What happens during peak morning up-peak vs evening down-peak?**
   **A:** The dispatcher dynamically swaps `SchedulingStrategy` (e.g., `LOOK` during normal hours, zone-partitioned `SCAN` during morning up-peak).
4. **Q: How are weight overload and fire/emergency overrides handled?**
   **A:** Load cells trigger `OVERLOAD` (hold doors open, reject movement); fire alarm transitions cars to `EMERGENCY_RECALL` (return to ground floor and open doors).

---

## 2. Back-of-the-Envelope Capacity Estimation

- **Scale (Cloud Platform across 10,000 buildings, 80,000 cars):**
  - **Trips:** 500 trips/car/day = `40M trips/day` (`~463 avg QPS`, `~2,500 peak QPS` at 9 AM).
  - **Telemetry (1 Hz car position + door + load):** `80,000 QPS` continuous ingest.
- **Storage per Year:**
  - Trip log ≈ 256 B -> `40M * 365 * 256 B ≈ 3.7 TB/year`.
  - Telemetry downsampled to 10s rollups in TimescaleDB -> `~25 TB/year`.
- **Redis RAM (Live Building State):**
  - `80,000 cars * 512 B ≈ 40 MB` (negligible).

---

## 3. Requirements

### Functional
- Handle external hall calls `(floor, direction)` and internal car button presses `(car_id, target_floor)`.
- Support pluggable scheduling algorithms (`LOOK`, `SCAN`, `NearestCar`).
- Broadcast floor/direction updates to hall & car displays via Observer / Pub-Sub.
- Support `MAINTENANCE` mode per car without disrupting other cars.

### Non-Functional
- **Low Latency:** Local dispatch decision `< 20 ms` p99.
- **Starvation Freedom:** `LOOK`/`SCAN` guarantees bounded wait time; no request is starved indefinitely.
- **Safety & Determinism:** Thread-safe state transitions; doors never open while moving.

---

## 4. High-Level Architecture

```mermaid
graph TD
    Hall["Hall Buttons & Kiosks"] -->|CAN Bus / RS-485| Edge["Local Edge Dispatcher (LOOK/SCAN)"]
    Edge -->|Motor Commands| Cars["Elevator Cars (PLC + Sensors)"]
    Edge -->|Floor Updates| Displays["Hall & Car Displays (Observers)"]
    Edge -->|MQTT / TLS| Cloud["Cloud Telemetry Ingest"]
    Cloud --> TSDB["TimescaleDB (Trip & Sensor History)"]
    Cloud --> Kafka["Kafka (Anomaly & Predictive Maint)"]
    Admin["React Building Ops Console"] -->|WebSocket / REST| Cloud
```

---

## 5. API Design

### `POST /v1/buildings/{building_id}/requests/external`
```json
{
  "floor": 12,
  "direction": "UP"
}
```
Response `202 Accepted`:
```json
{
  "assigned_car_id": "CAR-3",
  "estimated_wait_sec": 14
}
```

### `PATCH /v1/buildings/{building_id}/cars/{car_id}/mode`
```json
{
  "mode": "MAINTENANCE",
  "reason": "Cable inspection"
}
```

### `GET /v1/buildings/{building_id}/trips?cursor=<opaque>&limit=100`
Cursor-paginated trip history for analytics.

---

## 6. Database Schema & Indexes

```sql
CREATE TABLE elevator_cars (
    building_id     VARCHAR(64) NOT NULL,
    car_id          VARCHAR(32) NOT NULL,
    current_floor   INT NOT NULL,
    state           VARCHAR(24) NOT NULL,
    capacity_kg     INT NOT NULL,
    PRIMARY KEY (building_id, car_id)
);

CREATE TABLE elevator_trips (
    trip_id         UUID PRIMARY KEY,
    building_id     VARCHAR(64) NOT NULL,
    car_id          VARCHAR(32) NOT NULL,
    origin_floor    INT NOT NULL,
    dest_floor      INT NOT NULL,
    wait_time_ms    INT NOT NULL,
    started_at      TIMESTAMPTZ NOT NULL
);

CREATE INDEX idx_trips_building_time
    ON elevator_trips (building_id, started_at DESC, trip_id DESC);
```

---

## 7. Deep Dives & Failure Modes

1. **SCAN vs LOOK vs NearestCar:**
   - `NearestCar` minimizes immediate distance but can thrash or ignore direction, causing starvation under heavy load.
   - `SCAN` sweeps all the way from `min_floor` to `max_floor` even if no requests exist at the extremes.
   - `LOOK` reverses direction as soon as there are no further requests ahead in the current sweep—optimal for both wait time and energy.
2. **Thread-Safe Multi-Car Dispatch:**
   All car selection and queue mutations happen under a single `RLock` in `ElevatorDispatcher` (or actor-per-building) so two simultaneous hall calls cannot race on the same car's score.
3. **React Building Ops Console:**
   Uses WebSocket streaming to render live shaft positions at 2–5 FPS with optimistic maintenance toggles (`If-Match` versioned).

---

## 8. Observability & Tradeoffs

- **Metrics:** `elevator_wait_time_p95`, `elevator_door_fault_count`, `dispatcher_queue_depth`, `car_idle_ratio`.
- **Alerts:** Page building engineering if `wait_time_p95 > 45s` or if a car stays in `DOOR_OPEN` > 30s.

| Decision | Chosen | Alternative | Tradeoff |
|---|---|---|---|
| Default Scheduler | `LOOK` | `NearestCar` / `SCAN` | Avoids wasted travel to empty top/bottom floors |
| Dispatch Topology | Local Edge + Cloud Sync | Cloud-Only Dispatch | Zero internet dependency for physical safety |
