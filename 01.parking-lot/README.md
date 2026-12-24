# 01. Parking Lot System

High-Level Design (HLD), Low-Level Design (LLD), and runnable, thread-safe Python code for a production-grade **Parking Lot System**.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (capacity estimates, architecture, API + idempotency, schema + indexes, deep dives, failure modes, tradeoffs, observability)
- [`lld.md`](lld.md) — Senior LLD guide (45-min flow, UML diagram, patterns, lock ordering, concurrency invariants, edge cases)
- `src/` — Runnable, dependency-free Python 3.10+ implementation + unit/concurrency tests:
  - [`enums.py`](src/enums.py) — `VehicleType`, `SpotType`, `VEHICLE_SPOT_COMPATIBILITY`, `PaymentType`, `PaymentStatus`, `TicketStatus`
  - [`models_vehicle.py`](src/models_vehicle.py) — `Vehicle` hierarchy + `VehicleFactory`
  - [`models_spot.py`](src/models_spot.py) — Thread-safe `ParkingSpot` with atomic `try_assign_vehicle` / `release_vehicle`
  - [`models_ticket_payment.py`](src/models_ticket_payment.py) — `ParkingTicket`, `Payment`, `PaymentProcessor` interface & idempotent mock
  - [`pricing.py`](src/pricing.py) — `HourlyPricingStrategy`, `DailyPricingStrategy`, `PeakHourPricingDecorator`, `LostTicketPricingStrategy` (`Decimal` money math)
  - [`observers.py`](src/observers.py) — `AvailabilityPublisher` (snapshot-outside-lock), `DisplayBoard`, `ParkingFloor`
  - [`parking_lot_service.py`](src/parking_lot_service.py) — Injectable `ParkingLot` facade + `SpotAllocationStrategy` + rollback-safe checkout
  - [`main.py`](src/main.py) — End-to-end demo + `ThreadPoolExecutor` race test
  - [`test_parking_lot.py`](src/test_parking_lot.py) — `unittest` suite covering compatibility fallback, pricing, payment failure rollback, and concurrency

## Run Locally
```bash
cd "01.parking-lot/src"
python main.py
python -m unittest test_parking_lot.py -v
```
