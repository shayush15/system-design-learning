# 17. Restaurant Management System

High-Level Design (HLD), Low-Level Design (LLD), and runnable, thread-safe Python code for a **Restaurant Management System** supporting table reservations (interval conflict checks), digital menus, kitchen order state machine, KDS Observer notifications, and `Decimal` billing with tax/tip strategies.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (capacity math, multi-branch Postgres schema + `EXCLUDE USING gist` table reservations, KDS WebSocket/Outbox sync, offline POS mode, React KDS/POS UX)
- [`lld.md`](lld.md) — Senior LLD guide (UML diagram, Order State machine, KDS Observer, `Decimal` BillingStrategy, concurrency invariants)
- `src/` — Runnable, dependency-free Python 3.10+ implementation + tests:
  - [`enums.py`](src/enums.py) — `TableStatus`, `OrderStatus`, `MenuCategory`, `ReservationStatus`
  - [`models.py`](src/models.py) — `MenuItem`, `OrderItem`, `Table`, `Reservation`
  - [`observers.py`](src/observers.py) — `KitchenObserver`, `KitchenDisplaySystem`
  - [`billing.py`](src/billing.py) — `BillingStrategy`, `StandardBillingStrategy`, `SplitEvenlyBillingStrategy` (`Decimal`)
  - [`service.py`](src/service.py) — Thread-safe `RestaurantService`
  - [`main.py`](src/main.py) — End-to-end reservation, KDS, and split-bill simulation
  - [`test_restaurant.py`](src/test_restaurant.py) — `unittest` suite

## Run Locally
```bash
cd "17.restaurant-management-system/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
