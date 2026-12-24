# 15. Inventory Management System

High-Level Design (HLD), Low-Level Design (LLD), and runnable, thread-safe Python code for a production-grade **Multi-Warehouse Inventory Management System**.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (capacity estimates, architecture, REST API + `Idempotency-Key`, Postgres/Redis schema + partial indexes, soft-reservation TTL & outbox deep dives, tradeoffs, observability)
- [`lld.md`](lld.md) — Senior LLD guide (45-min flow, UML diagram, Strategy/Observer/CAS patterns, deterministic lock ordering, concurrency invariants, edge cases)
- `src/` — Runnable, dependency-free Python 3.10+ implementation + unit/concurrency tests:
  - [`enums.py`](src/enums.py) — `ReservationStatus`, `StockMovementType`, `AlertSeverity`
  - [`models.py`](src/models.py) — `SKU`, `Warehouse`, `WarehouseStock`, `Reservation`, `LowStockEvent`, `StockLedgerEntry`, domain exceptions
  - [`observers.py`](src/observers.py) — `InventoryObserver`, `LowStockAlertPublisher` (snapshot-outside-lock), `ProcurementAlertObserver`, `AuditMetricsObserver`
  - [`strategies.py`](src/strategies.py) — `AllocationStrategy`, `SingleWarehouseFirstStrategy`, `SplitWarehouseStrategy`
  - [`service.py`](src/service.py) — `InventoryService` with soft reservations (TTL), idempotent reserve/commit/release, optimistic CAS, deterministic multi-SKU locking
  - [`main.py`](src/main.py) — End-to-end simulation + `ThreadPoolExecutor` oversell test
  - [`test_inventory.py`](src/test_inventory.py) — `unittest` suite covering allocation, TTL expiry, idempotency, CAS conflicts, low-stock alerts, and concurrency

## Run Locally
```bash
cd "15.inventory-management-system/src"
python -B main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
