# High-Level Design: Intelligent Traffic Control System

## 1. Problem Statement & Clarifying Questions

Design a city-wide traffic signal control system managing thousands of 4-way intersections with pedestrian crosswalks, inductive-loop/camera vehicle sensors, and emergency vehicle preemption (EVP).

1. **Q: What happens if the central cloud or cellular backhaul goes down?**
   **A:** Each intersection runs an autonomous local Edge Signal Controller (NEMA/ATC cabinet) with a hardware Conflict Monitor Unit (CMU) that enforces safety invariants locally and falls back to fixed-time plans if disconnected.
2. **Q: How is safety guaranteed so North-South and East-West never show Green simultaneously?**
   **A:** The intersection is modeled as a single state machine with an explicit all-red clearance or yellow transition before switching axes, backed in hardware by a CMU that trips to all-way flashing red on conflict.
3. **Q: How does Emergency Vehicle Preemption (EVP) work?**
   **A:** V2X/Opticom receivers or GPS geofencing trigger an `EmergencyOverride` for a target axis; if the conflicting axis is currently `GREEN`, it must safely transition through a shortened `YELLOW` clearance before granting `GREEN` to the emergency axis.
4. **Q: Do we support adaptive green-wave timing based on traffic density?**
   **A:** Yes—inductive loops and edge cameras publish queue lengths; a regional coordinator adjusts `PhaseConfig` durations dynamically between cycles.

---

## 2. Back-of-the-Envelope Capacity Estimation

- **Scale:** 10,000 intersections across a metro area.
- **Sensor & Signal Telemetry:** 1 event/sec/intersection = `10,000 QPS` continuous ingest.
- **Emergency Preemptions:** ~5,000/day (`< 1 QPS` avg, localized bursts).
- **Storage per Year:**
  - Signal phase & sensor rollup (5s) ≈ 200 B -> `10K * 17,280/day * 365 * 200 B ≈ 12.6 TB/year` (compressed TimescaleDB).
- **Redis RAM (Live Intersection State):**
  - `10,000 * 2 KB ≈ 20 MB`.

---

## 3. Requirements

### Functional
- Cycle North-South and East-West signals (`GREEN -> YELLOW -> RED`) with configurable durations.
- Latch pedestrian walk button requests and serve `PEDESTRIAN_WALK` (all-vehicular `RED`) safely between phases.
- Support `EmergencyVehicleOverride` for an axis and clean release back to normal cycling.
- Notify signal/sensor observers on every phase transition.

### Non-Functional
- **Safety Invariant:** Conflicting vehicular axes are *never* `GREEN` or `YELLOW` at the same time; vehicular signals are *never* `GREEN` during `PEDESTRIAN_WALK`.
- **Determinism:** Local state transitions execute in `< 5 ms`.
- **Auditability:** Every emergency override and phase change is logged with UTC timestamps.

---

## 4. High-Level Architecture

```mermaid
graph TD
    Sensors["Loop Detectors / Pedestrian Buttons / V2X"] -->|GPIO / CAN| Edge["Local Intersection Controller (State Machine)"]
    Edge -->|Signal Actuation| Lights["Traffic & Pedestrian Signals (Observers)"]
    Edge -->|MQTT / TLS| Regional["Regional Green-Wave Coordinator"]
    Regional --> TSDB["TimescaleDB (Telemetry & Overrides)"]
    Regional --> Kafka["Kafka (Congestion & EVP Events)"]
    OpsUI["React Traffic Ops Map"] -->|WebSocket + REST| Regional
```

---

## 5. API Design

### `PUT /v1/intersections/{intersection_id}/config`
Headers: `If-Match: "<etag>"`
```json
{
  "ns_green_sec": 30,
  "ew_green_sec": 25,
  "yellow_sec": 4,
  "pedestrian_walk_sec": 12
}
```

### `POST /v1/intersections/{intersection_id}/preempt`
Headers: `Idempotency-Key: <uuid>`
```json
{
  "vehicle_id": "AMB-409",
  "axis": "NORTH_SOUTH",
  "ttl_sec": 30
}
```

---

## 6. Database Schema & Indexes

```sql
CREATE TABLE intersections (
    intersection_id VARCHAR(64) PRIMARY KEY,
    corridor_id     VARCHAR(64) NOT NULL,
    ns_green_sec    SMALLINT NOT NULL,
    ew_green_sec    SMALLINT NOT NULL,
    yellow_sec      SMALLINT NOT NULL,
    ped_walk_sec    SMALLINT NOT NULL,
    version         INT NOT NULL DEFAULT 1
);

CREATE TABLE emergency_overrides (
    override_id     UUID PRIMARY KEY,
    idempotency_key VARCHAR(128) NOT NULL UNIQUE,
    intersection_id VARCHAR(64) NOT NULL REFERENCES intersections(intersection_id),
    vehicle_id      VARCHAR(64) NOT NULL,
    axis            VARCHAR(16) NOT NULL,
    started_at      TIMESTAMPTZ NOT NULL,
    ended_at        TIMESTAMPTZ
);

CREATE INDEX idx_overrides_active
    ON emergency_overrides (intersection_id)
    WHERE ended_at IS NULL;
```

---

## 7. Deep Dives & Failure Modes

1. **Safe Emergency Preemption (No Instant Red-to-Green Snap):**
   Snapping a conflicting `GREEN` directly to `RED` causes rear-end collisions. Even in `EmergencyOverride`, if the conflicting axis is `GREEN`, the controller forces a minimum `YELLOW` clearance before entering `EmergencyOverrideState`.
2. **Pedestrian Starvation Prevention:**
   Pedestrian button presses are latched in a boolean flag and served at the next safe phase boundary (`RED` on all vehicular axes).
3. **React Traffic Ops Map:**
   Renders live corridor signal colors via WebSocket delta frames and allows operators to push `PhaseConfig` updates with optimistic UI + `If-Match` version checks.

---

## 8. Observability & Tradeoffs

- **Metrics:** `intersection_cycle_drift_ms`, `evp_response_latency_ms`, `pedestrian_wait_sec_p95`, `conflict_monitor_trips`.
- **Alerts:** Page immediately on any `conflict_monitor_trips > 0` or intersection heartbeat loss > 15s.

| Decision | Chosen | Alternative | Tradeoff |
|---|---|---|---|
| Conflict Safety | Single Intersection State Machine | Independent Per-Axis Timers | Impossible for two axes to desync into dual-green |
| EVP Transition | Mandatory Yellow Clearance | Instant Hard Cutoff | Adds 2–4s to preemption, prevents intersection crashes |
