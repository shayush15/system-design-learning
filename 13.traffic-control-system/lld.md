# Low-Level Design: Traffic Control System

## 1. 45-Minute LLD Interview Flow

1. **0–5 min:** Clarify 4-way intersection (`NORTH_SOUTH` vs `EAST_WEST`), pedestrian walk phase, configurable durations, and emergency vehicle override.
2. **5–12 min:** Define `SignalColor`, `PedestrianSignal`, `PhaseType`, `PhaseConfig`, and `IntersectionSnapshot`.
3. **12–25 min:** Design State Pattern (`NS_GREEN -> NS_YELLOW -> (PED_WALK?) -> EW_GREEN -> EW_YELLOW -> ...` + `EMERGENCY_OVERRIDE`) and Observer Pattern for signal/sensor listeners.
4. **25–38 min:** Implement `IntersectionController` with `RLock`, `tick(seconds)`, `request_pedestrian_walk()`, and `trigger_emergency(axis)` / `clear_emergency()`.
5. **38–45 min:** Verify safety invariants on every tick, pedestrian latching, emergency preemption, and concurrent requests.

---

## 2. Core Entities, Enums & Invariants

- **Enums:** `DirectionAxis` (`NORTH_SOUTH`, `EAST_WEST`), `SignalColor` (`RED`, `YELLOW`, `GREEN`), `PedestrianSignal` (`DONT_WALK`, `WALK`), `PhaseType`.
- **Invariants:**
  - Never `(ns_signal in {GREEN, YELLOW}) and (ew_signal in {GREEN, YELLOW})`.
  - During `PEDESTRIAN_WALK`, both `ns_signal == RED` and `ew_signal == RED`.
  - All `PhaseConfig` durations must be strictly positive (`>= 1` second).

---

## 3. UML Class Diagram

```mermaid
classDiagram
    class IntersectionController {
        -IntersectionState _state
        -PhaseConfig _config
        -bool _pedestrian_requested
        -List~SignalObserver~ _observers
        -RLock _lock
        +tick(seconds)
        +request_pedestrian_walk()
        +trigger_emergency(axis)
        +clear_emergency()
    }

    class IntersectionState {
        <<interface>>
        +phase_type
        +ns_signal
        +ew_signal
        +ped_signal
        +duration(config) int
        +next_state(ctx) IntersectionState
    }

    class NorthSouthGreenState
    class NorthSouthYellowState
    class EastWestGreenState
    class EastWestYellowState
    class PedestrianWalkState
    class EmergencyOverrideState

    IntersectionState <|.. NorthSouthGreenState
    IntersectionState <|.. NorthSouthYellowState
    IntersectionState <|.. EastWestGreenState
    IntersectionState <|.. EastWestYellowState
    IntersectionState <|.. PedestrianWalkState
    IntersectionState <|.. EmergencyOverrideState
    IntersectionController --> IntersectionState
    IntersectionController --> SignalObserver
```

---

## 4. Design Patterns & Why

1. **State Pattern (`IntersectionState`):**
   - *Why:* Each phase encapsulates its exact `ns_signal`, `ew_signal`, `ped_signal`, configurable `duration(config)`, and `next_state(ctx)` transition rule. Adding `PEDESTRIAN_WALK` only when `_pedestrian_requested` is true becomes a clean local decision in the `YellowState.next_state()`.
2. **Observer Pattern (`SignalObserver`):**
   - *Why:* Physical LED controllers, crosswalk countdown displays, and telemetry recorders subscribe to `IntersectionController` and receive immutable `IntersectionSnapshot`s on every state change.
3. **Dependency Injection:**
   - *Why:* `PhaseConfig` and `SignalObserver`s are injected into `IntersectionController`, making deterministic time-step testing trivial without `time.sleep()`.

---

## 5. Runnable Code Layout

- `src/enums.py` — `DirectionAxis`, `SignalColor`, `PedestrianSignal`, `PhaseType`, exceptions.
- `src/models.py` — `PhaseConfig`, `IntersectionSnapshot`.
- `src/observers.py` — `SignalObserver`, `ConsoleSignalObserver`, `RecordingSignalObserver`.
- `src/states.py` — `IntersectionState` and all concrete phase states.
- `src/controller.py` — Thread-safe `IntersectionController`.
- `src/main.py` — End-to-end simulation.
- `src/test_traffic_control.py` — `unittest` suite.

---

## 6. Concurrency Invariants, Edge Cases & Extensions

- **Thread Safety:** `IntersectionController` guards `tick()`, `request_pedestrian_walk()`, `trigger_emergency()`, and `update_config()` with `threading.RLock()`.
- **Edge Cases:**
  - `tick(100)` across multiple phase boundaries advances cleanly second-by-second without skipping intermediate yellow/pedestrian phases.
  - `clear_emergency()` while in `EmergencyOverrideState` resumes safely into `EastWestGreenState` or `NorthSouthGreenState` (or `Yellow` clearance).
