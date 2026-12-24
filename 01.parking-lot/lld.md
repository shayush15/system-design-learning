# Parking Lot System — Low-Level Design (LLD)

## 1. 45-Minute LLD Interview Flow
1. **Clarify Requirements & Constraints** (spot fallback rules, concurrency, payment failure handling, lost tickets).
2. **Core Entities, Enums & Invariants** (`ParkingSpot`, `ParkingFloor`, `ParkingLot`, `ParkingTicket`, `Payment`, `Vehicle`).
3. **Class Diagram & Relationships** (composition vs aggregation vs dependency).
4. **Design Patterns** (Strategy, Decorator, Factory, Observer, Ports/Adapters).
5. **Concurrency, Edge Cases & Unit Tests** (atomic assign/release, checkout guard, lock ordering, rollback).

---

## 2. Core Entities & Compatibility Matrix

- **Enums:** `VehicleType` (`MOTORCYCLE`, `CAR`, `ELECTRIC_CAR`, `VAN`, `TRUCK`), `SpotType` (`MOTORCYCLE`, `COMPACT`, `LARGE`, `ELECTRIC`), `TicketStatus` (`ACTIVE`, `PAYING`, `PAID`, `LOST`), `PaymentType`, `PaymentStatus`.
- **Compatibility Fallback (`VEHICLE_SPOT_COMPATIBILITY`):**
  - `MOTORCYCLE` → `MOTORCYCLE` → `COMPACT` → `LARGE`
  - `CAR` → `COMPACT` → `LARGE`
  - `ELECTRIC_CAR` → `ELECTRIC` → `COMPACT` → `LARGE`
  - `VAN` / `TRUCK` → `LARGE`

---

## 3. UML Class Diagram

```mermaid
classDiagram
    direction LR

    class ParkingLot {
        -dict~int, ParkingFloor~ _floors
        -dict~str, ParkingTicket~ _active_tickets
        -dict~str, str~ _active_plate_index
        +AvailabilityPublisher publisher
        +add_floor(ParkingFloor floor)
        +assign_spot(Vehicle vehicle) ParkingTicket
        +find_active_ticket_by_plate(str plate) ParkingTicket
        +checkout(str ticket_id, PaymentType, PricingStrategy) Decimal
    }

    class SpotAllocationStrategy {
        <<interface>>
        +allocate(list~ParkingFloor~, Vehicle) ParkingSpot
    }

    class NearestCompatibleSpotStrategy {
        +allocate(list~ParkingFloor~, Vehicle) ParkingSpot
    }

    class ParkingFloor {
        +int floor_number
        -dict~SpotType, list~ParkingSpot~~ _spots_by_type
        +add_spot(ParkingSpot spot)
        +find_and_assign_spot(Vehicle, SpotType) ParkingSpot
        +release_spot(ParkingSpot spot) bool
    }

    class ParkingSpot {
        +str spot_id
        +int floor_number
        +SpotType spot_type
        +int distance_from_entry
        +try_assign_vehicle(Vehicle) bool
        +release_vehicle() bool
    }

    class AvailabilityPublisher {
        +add_observer(SpotObserver)
        +register_spot(int, SpotType, bool)
        +update_availability(int, SpotType, int) int
    }

    class SpotObserver {
        <<interface>>
        +update(int floor, SpotType, int free_count)
    }

    class DisplayBoard {
        +str board_id
        +update(int floor, SpotType, int free_count)
    }

    class Vehicle {
        <<abstract>>
        +str license_plate
        +VehicleType vehicle_type
    }

    class VehicleFactory {
        +create(VehicleType, str plate) Vehicle
    }

    class PricingStrategy {
        <<interface>>
        +calculate_fee(ParkingTicket) Decimal
    }

    class HourlyPricingStrategy
    class DailyPricingStrategy
    class PeakHourPricingDecorator
    class LostTicketPricingStrategy

    class PaymentProcessor {
        <<interface>>
        +charge(Decimal, PaymentType, str idempotency_key) bool
    }

    class ParkingTicket {
        +str ticket_id
        +datetime entry_time
        +datetime exit_time
        +TicketStatus status
    }

    class Payment {
        +str payment_id
        +Decimal amount
        +str idempotency_key
        +PaymentStatus status
        +process(PaymentProcessor) bool
    }

    ParkingLot *-- ParkingFloor : owns
    ParkingFloor *-- ParkingSpot : owns
    ParkingLot o-- ParkingTicket : tracks active
    ParkingLot --> AvailabilityPublisher : publishes
    ParkingLot --> SpotAllocationStrategy : delegates
    ParkingLot --> PaymentProcessor : charges via
    AvailabilityPublisher o-- SpotObserver : notifies
    SpotObserver <|.. DisplayBoard
    SpotAllocationStrategy <|.. NearestCompatibleSpotStrategy
    PricingStrategy <|.. HourlyPricingStrategy
    PricingStrategy <|.. DailyPricingStrategy
    PricingStrategy <|.. LostTicketPricingStrategy
    PricingStrategy <|.. PeakHourPricingDecorator : wraps
    VehicleFactory ..> Vehicle : creates
    ParkingTicket --> ParkingSpot : assigned
    ParkingTicket --> Vehicle : belongs to
    ParkingTicket o-- Payment : settled by
```

---

## 4. Design Patterns & Why (Not Just Names!)

1. **Strategy Pattern** (`PricingStrategy`, `SpotAllocationStrategy`): Swap fee rules (hourly/daily/lost) or allocation policy (nearest-to-entry vs floor-balanced) without modifying `ParkingLot`.
2. **Decorator Pattern** (`PeakHourPricingDecorator`): Stack surge multipliers on top of *any* base pricing strategy without subclass explosion (`PeakHourly`, `PeakDaily`, etc.).
3. **Observer Pattern** (`AvailabilityPublisher` → `DisplayBoard`): Decouples gate transactions from live LED boards, dashboards, and mobile pushes.
4. **Factory Pattern** (`VehicleFactory`): Centralizes input-to-class mapping for vehicle instantiation.
5. **Ports & Adapters / DIP** (`PaymentProcessor`): Keeps Stripe/Razorpay SDKs out of domain logic and enables testing failure/idempotency cleanly.
6. **Why Dependency Injection over Mutable Singleton?**
   - Classic tutorials make `ParkingLot` a global Singleton, which breaks isolated unit tests and fails when modeling multiple garages.
   - Our `ParkingLot` is instantiated normally and wired via constructor injection — instantiate one per lot in production, fresh instances per unit test.

---

## 5. Runnable Code Layout (`01.parking-lot/src/`)

| File | Responsibility |
| :--- | :--- |
| [`src/enums.py`](src/enums.py) | Enums + `VEHICLE_SPOT_COMPATIBILITY` fallback matrix |
| [`src/models_vehicle.py`](src/models_vehicle.py) | `Vehicle` hierarchy + `VehicleFactory` |
| [`src/models_spot.py`](src/models_spot.py) | Atomic thread-safe `ParkingSpot` |
| [`src/models_ticket_payment.py`](src/models_ticket_payment.py) | `ParkingTicket`, `Payment`, `PaymentProcessor`, `MockPaymentProcessor` |
| [`src/pricing.py`](src/pricing.py) | `Decimal` pricing strategies + `PeakHourPricingDecorator` |
| [`src/observers.py`](src/observers.py) | `AvailabilityPublisher`, `DisplayBoard`, `ParkingFloor` |
| [`src/parking_lot_service.py`](src/parking_lot_service.py) | `ParkingLot` service + `NearestCompatibleSpotStrategy` |
| [`src/main.py`](src/main.py) | Full demo + concurrency race test + payment rollback check |
| [`src/test_parking_lot.py`](src/test_parking_lot.py) | `unittest` suite (fallback, duplicate plate, pricing, rollback, concurrency) |

---

## 6. Concurrency Invariants & Edge Cases

### Concurrency Bugs We Explicitly Prevented
1. **No check-then-act double booking:** `ParkingSpot.try_assign_vehicle()` checks compatibility and `_is_free` *inside* `self._lock` and returns `bool`.
2. **No double-release counter drift:** `ParkingSpot.release_vehicle()` returns `False` if already free, so availability counts are never double-incremented.
3. **No deadlock during observer broadcast:** `AvailabilityPublisher.update_availability()` snapshots `_observers` under lock and invokes `obs.update()` *outside* the lock.
4. **No concurrent double-charging:** `checkout()` locks `ticket.lock` and atomically transitions `ACTIVE → PAYING` before invoking `PaymentProcessor.charge()` *outside* `ParkingLot._lock`.
5. **No duplicate active plates:** `assign_spot()` checks and inserts into `_active_plate_index` under `ParkingLot._lock` (rolling back the spot if two gates raced the exact same plate!).
6. **Lock ordering:** Never acquire `ParkingLot._lock` while holding `ticket.lock` or `ParkingSpot._lock` → guarantees freedom from lock-inversion deadlocks.

### Edge Cases Handled
| Scenario | Behavior |
| :--- | :--- |
| Lot full for vehicle type | Returns `None` cleanly (API returns `409 Conflict`) |
| Same license plate enters twice | Raises `ValueError` and releases raced spot |
| Payment gateway failure | Ticket rolls back `PAYING → ACTIVE`, `exit_time` reset, spot stays occupied |
| Lost ticket | `find_active_ticket_by_plate()` + `LostTicketPricingStrategy` + `mark_lost=True` |
| Micro-stay (e.g. 5 min) | `math.ceil` bills minimum 1 hour / 1 day in exact `Decimal` |

### Follow-Up Extensions to Mention
- **Min-Heap per `(floor, spot_type)`:** Reduces nearest-spot lookup from `O(S)` scan to `O(log S)` push/pop.
- **Distributed scale:** Move spot locking to Postgres `FOR UPDATE SKIP LOCKED` and availability broadcasts to Transactional Outbox + Redis Pub/Sub (see [`hld.md`](hld.md)).
