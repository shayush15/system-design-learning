# Low-Level Design: Elevator System

## 1. 45-Minute LLD Interview Flow

1. **0–5 min:** Clarify floors (`0..N`), car count, external vs internal requests, and maintenance mode.
2. **5–12 min:** Identify `ElevatorCar`, `ElevatorDispatcher`, `SchedulingStrategy`, `FloorDisplayObserver`, and `CarState`.
3. **12–25 min:** Design State Pattern for car movement (`Idle`, `MovingUp`, `MovingDown`, `DoorOpen`, `Maintenance`), Strategy Pattern for `LOOK`/`SCAN`/`NearestCar`, and Observer Pattern for displays.
4. **25–38 min:** Implement `ElevatorCar.step()` discrete-tick simulation + `ElevatorDispatcher` with `RLock`.
5. **38–45 min:** Verify direction reversal (`LOOK`), maintenance car exclusion, observer updates, and concurrent request submission.

---

## 2. Core Entities, Enums & Invariants

- **Enums:** `Direction` (`UP`, `DOWN`, `IDLE`), `CarStateType` (`IDLE`, `MOVING_UP`, `MOVING_DOWN`, `DOOR_OPEN`, `MAINTENANCE`), `RequestSource` (`INTERNAL`, `EXTERNAL`).
- **Invariants:**
  - `min_floor <= car.current_floor <= max_floor`.
  - A car in `MAINTENANCE` state is never assigned new external requests.
  - Upward targets (`up_stops`) are served in ascending order; downward targets (`down_stops`) in descending order.
  - `ElevatorCar` notifies all registered `FloorDisplayObserver`s on every floor change or door event.

---

## 3. UML Class Diagram

```mermaid
classDiagram
    class ElevatorDispatcher {
        -List~ElevatorCar~ _cars
        -SchedulingStrategy _strategy
        -RLock _lock
        +request_external(floor, direction) ElevatorCar
        +request_internal(car_id, target_floor)
        +step_all()
        +set_strategy(strategy)
    }

    class SchedulingStrategy {
        <<interface>>
        +select_car(cars, request) ElevatorCar
    }

    class LookStrategy
    class ScanStrategy
    class NearestCarStrategy

    SchedulingStrategy <|.. LookStrategy
    SchedulingStrategy <|.. ScanStrategy
    SchedulingStrategy <|.. NearestCarStrategy

    class ElevatorCar {
        -CarStateType state
        -int current_floor
        -Direction direction
        -set~int~ up_stops
        -set~int~ down_stops
        +add_stop(floor)
        +step()
    }

    class FloorDisplayObserver {
        <<interface>>
        +on_car_update(snapshot)
    }

    ElevatorDispatcher --> SchedulingStrategy
    ElevatorDispatcher --> ElevatorCar
    ElevatorCar --> FloorDisplayObserver
```

---

## 4. Design Patterns & Why

1. **Strategy Pattern (`SchedulingStrategy`):**
   - *Why:* Decouples car-selection scoring (`LOOK`, `SCAN`, `NearestCar`) from `ElevatorDispatcher`. The dispatcher can swap algorithms at runtime (e.g., morning peak vs night).
   - *Tradeoff:* Scoring strategies inspect car snapshots (`current_floor`, `direction`, `stops`), which is O(num_cars) per request—sub-microsecond for 8–20 cars.
2. **State Pattern (`CarStateType` / state handlers):**
   - *Why:* Guarantees a car in `MAINTENANCE` cannot accept movement commands and cleanly separates `MOVING_UP`, `MOVING_DOWN`, `DOOR_OPEN`, and `IDLE` transitions during each simulation tick.
3. **Observer Pattern (`FloorDisplayObserver`):**
   - *Why:* Hallway displays, in-car LEDs, and telemetry loggers subscribe to `ElevatorCar` without coupling display I/O to motor scheduling.

---

## 5. Runnable Code Layout

- `src/enums.py` — `Direction`, `CarStateType`, `RequestSource`, exceptions.
- `src/models.py` — `ElevatorRequest`, `CarSnapshot`.
- `src/observers.py` — `FloorDisplayObserver`, `RecordingDisplayObserver`, `ConsoleDisplayObserver`.
- `src/strategies.py` — `SchedulingStrategy`, `NearestCarStrategy`, `ScanStrategy`, `LookStrategy`.
- `src/car.py` — `ElevatorCar` with `up_stops`/`down_stops` heaps/sets and `step()`.
- `src/dispatcher.py` — Thread-safe `ElevatorDispatcher`.
- `src/main.py` — Multi-car simulation.
- `src/test_elevator.py` — `unittest` suite.

---

## 6. Concurrency Invariants, Edge Cases & Extensions

- **Thread Safety:** `ElevatorDispatcher` uses `threading.RLock()` around `request_external`, `request_internal`, `step_all`, and `set_strategy`.
- **Edge Cases:**
  - Requesting the floor where a car is already stopped opens doors immediately (`DOOR_OPEN`).
  - If all cars are in `MAINTENANCE`, `NoAvailableCarError` is raised cleanly.
  - Out-of-bounds floor raises `InvalidFloorError`.
