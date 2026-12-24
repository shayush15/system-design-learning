# Design Traffic Control System (`13.traffic-control-system`)

Senior-level System Design & Low-Level Design module for an **Intelligent Urban Traffic Signal & Emergency Preemption System**.

## Contents

- [hld.md](./hld.md) — High-Level Design: city-wide intersection capacity estimation, edge PLC fail-safe + cloud green-wave coordination, MQTT/V2X contracts, Postgres/TimescaleDB schemas, and failure modes.
- [lld.md](./lld.md) — Low-Level Design: State Pattern (`Green`, `Yellow`, `Red`, `PedestrianWalk`, `EmergencyOverride`), configurable phase durations, conflict-matrix safety invariant (never two conflicting greens), and Observer Pattern for sensors/signals.
- `src/` — Dependency-free Python 3.10+ implementation:
  - `enums.py` — `DirectionAxis`, `SignalColor`, `PedestrianSignal`, `PhaseType`, domain exceptions
  - `models.py` — `PhaseConfig`, `IntersectionSnapshot`
  - `observers.py` — `SignalObserver` interface + `ConsoleSignalObserver`, `RecordingSignalObserver`
  - `states.py` — `IntersectionState` interface + `NorthSouthGreenState`, `NorthSouthYellowState`, `EastWestGreenState`, `EastWestYellowState`, `PedestrianWalkState`, `EmergencyOverrideState`
  - `controller.py` — Thread-safe `IntersectionController` (`RLock`) with discrete-second ticking, pedestrian request latching, and emergency vehicle preemption/release
  - `main.py` — End-to-end simulation (normal cycle, pedestrian walk request, emergency vehicle preemption & safe recovery)
  - `test_traffic_control.py` — `unittest` suite covering phase transitions, safety invariants, pedestrian walk, emergency override, and concurrent sensor/emergency events

## Run Locally

```bash
cd 13.traffic-control-system/src
python -B main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
