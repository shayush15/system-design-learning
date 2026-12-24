# Design Elevator System (`12.elevator-system`)

Senior-level System Design & Low-Level Design module for a **Multi-Elevator Smart Building Dispatch System**.

## Contents

- [hld.md](./hld.md) — High-Level Design: building capacity estimation, real-time edge dispatch + cloud telemetry, WebSocket/MQTT contracts, Postgres/TimescaleDB schemas, and failure modes.
- [lld.md](./lld.md) — Low-Level Design: State Pattern for elevator car lifecycle, Strategy Pattern (`LOOK`, `SCAN`, `NearestCar`) for request scheduling, Observer Pattern for floor/car displays, and thread-safe multi-elevator dispatcher.
- `src/` — Dependency-free Python 3.10+ implementation:
  - `enums.py` — `Direction`, `CarStateType`, `DoorState`, `RequestSource`, domain exceptions
  - `models.py` — `ElevatorRequest`, `CarSnapshot`
  - `observers.py` — `FloorDisplayObserver` interface + `ConsoleDisplayObserver`, `RecordingDisplayObserver`
  - `strategies.py` — `SchedulingStrategy` interface + `NearestCarStrategy`, `ScanStrategy`, `LookStrategy`
  - `car.py` — `ElevatorCar` with internal/external request queues, state transitions, and observer notifications
  - `dispatcher.py` — Thread-safe `ElevatorDispatcher` (`RLock`) coordinating multiple cars
  - `main.py` — End-to-end simulation comparing `LOOK` vs `NearestCar` scheduling
  - `test_elevator.py` — `unittest` suite covering car states, strategies, observers, maintenance isolation, and concurrent requests

## Run Locally

```bash
cd 12.elevator-system/src
python -B main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
