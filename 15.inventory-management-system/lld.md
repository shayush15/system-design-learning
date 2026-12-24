# Inventory Management System — Low-Level Design (LLD)

## 1. 45-Minute LLD Interview Flow

1. **Clarify Scope (5 min):** Multi-warehouse SKU stock, soft reserve with TTL vs. hard commit/release, allocation strategy (single-warehouse vs. split), low-stock observer alerts, idempotency, and optimistic + pessimistic concurrency.
2. **Core Entities & Invariants (10 min):** `Warehouse`, `SKU`, `WarehouseStock` (`available >= 0`, `reserved >= 0`, `version`), `Reservation` (state transitions `ACTIVE -> COMMITTED | RELEASED | EXPIRED`), `StockLedgerEntry`.
3. **Class Diagram & Patterns (10 min):** Strategy (`AllocationStrategy`), Observer (`LowStockAlertPublisher` with snapshot-outside-lock), Optimistic CAS + Pessimistic per-stock `RLock` with deterministic lock ordering.
4. **Implement Core Flows (15 min):** `reserve_stock` (idempotency check -> allocation plan -> sorted lock acquisition -> atomic reserve -> ledger + out-of-lock alert check), `commit_reservation`, `release_reservation`, `expire_stale_reservations`.
5. **Edge Cases & Concurrency Tests (5 min):** Partial cart failure rollback, TTL race with commit, CAS `OptimisticLockError`, `ThreadPoolExecutor` oversell verification.

---

## 2. Core Entities, Enums & Invariants

- **Enums:**
  - `ReservationStatus`: `ACTIVE`, `COMMITTED`, `RELEASED`, `EXPIRED`
  - `StockMovementType`: `RESTOCK`, `RESERVE`, `COMMIT`, `RELEASE`, `EXPIRE`, `ADJUST`
  - `AlertSeverity`: `WARNING` (at/below threshold), `CRITICAL` (out of stock: `available == 0`)
- **Invariants:**
  1. `available >= 0` and `reserved >= 0` at all times.
  2. `total_on_hand == available + reserved` is preserved by `RESERVE`, `RELEASE`, and `EXPIRE` (only `COMMIT`, `RESTOCK`, `ADJUST` change `total_on_hand`).
  3. `Reservation` transitions are terminal once leaving `ACTIVE`: `COMMITTED`, `RELEASED`, and `EXPIRED` cannot transition again.
  4. `version` monotonically increments on every `WarehouseStock` mutation.

---

## 3. UML Class Diagram

```mermaid
classDiagram
    class InventoryService {
        -stocks: dict
        -reservations: dict
        -idempotency_store: dict
        -allocation_strategy: AllocationStrategy
        -alert_publisher: LowStockAlertPublisher
        -clock: Callable
        +restock(warehouse_id, sku_id, qty)
        +adjust_stock_optimistic(warehouse_id, sku_id, delta, expected_version)
        +reserve_stock(order_id, items, idempotency_key, ttl_seconds) Reservation
        +commit_reservation(reservation_id, idempotency_key) Reservation
        +release_reservation(reservation_id, idempotency_key) Reservation
        +expire_stale_reservations() int
    }

    class WarehouseStock {
        +warehouse_id: str
        +sku_id: str
        +available: int
        +reserved: int
        +reorder_threshold: int
        +version: int
        +lock: RLock
        +reserve(qty: int)
        +commit(qty: int)
        +release(qty: int)
        +adjust_with_cas(delta: int, expected_version: int)
    }

    class Reservation {
        +reservation_id: str
        +order_id: str
        +idempotency_key: str
        +items: tuple
        +status: ReservationStatus
        +expires_at: datetime
        +lock: RLock
    }

    class AllocationStrategy {
        <<interface>>
        +allocate(sku_quantities, warehouses_by_sku) list
    }

    class SingleWarehouseFirstStrategy {
        +allocate(sku_quantities, warehouses_by_sku) list
    }

    class SplitWarehouseStrategy {
        +allocate(sku_quantities, warehouses_by_sku) list
    }

    class LowStockAlertPublisher {
        -observers: list
        +subscribe(observer: InventoryObserver)
        +notify(events: list)
    }

    class InventoryObserver {
        <<interface>>
        +on_low_stock(event: LowStockEvent)
    }

    InventoryService --> WarehouseStock
    InventoryService --> Reservation
    InventoryService --> AllocationStrategy
    InventoryService --> LowStockAlertPublisher
    AllocationStrategy <|.. SingleWarehouseFirstStrategy
    AllocationStrategy <|.. SplitWarehouseStrategy
    LowStockAlertPublisher --> InventoryObserver
```

---

## 4. Design Patterns & Why

1. **Strategy Pattern (`AllocationStrategy`):**
   - Decouples *how* multi-SKU carts are mapped to warehouses (`SingleWarehouseFirstStrategy` vs. `SplitWarehouseStrategy`) from `InventoryService` locking and persistence logic. New policies (e.g., `GeoProximityStrategy`) can be injected without touching reservation atomicity.
2. **Observer Pattern (`LowStockAlertPublisher` with Snapshot-Outside-Lock):**
   - `InventoryService` collects `LowStockEvent` value objects while holding stock locks, releases all locks, and *then* invokes `alert_publisher.notify(events)`.
   - **Tradeoff:** Prevents slow webhook/email observers from holding `RLock`s or causing deadlocks if an observer queries `InventoryService` back (re-entrancy).
3. **Dependency Injection over Global Singleton:**
   - `clock`, `allocation_strategy`, and `alert_publisher` are injected into `InventoryService.__init__`. This enables deterministic unit testing of TTL expiration without `time.sleep()`.
4. **Hybrid Pessimistic + Optimistic Concurrency:**
   - Checkout reservations use per-`(warehouse_id, sku_id)` `RLock`s acquired in **sorted `(warehouse_id, sku_id)` order** (pessimistic, zero-retry under contention).
   - Admin cycle-count adjustments use `expected_version` CAS (`OptimisticLockError` on mismatch) so human edits never overwrite concurrent checkouts.

---

## 5. Runnable Code Layout

- `src/enums.py` — `ReservationStatus`, `StockMovementType`, `AlertSeverity`
- `src/models.py` — Immutable value objects (`SKU`, `Warehouse`, `ReservationItem`, `LowStockEvent`, `StockLedgerEntry`), thread-safe `WarehouseStock`, `Reservation`, and domain exceptions
- `src/observers.py` — `InventoryObserver` protocol, `LowStockAlertPublisher`, `ProcurementAlertObserver`, `AuditMetricsObserver`
- `src/strategies.py` — `AllocationStrategy`, `SingleWarehouseFirstStrategy`, `SplitWarehouseStrategy`
- `src/service.py` — `InventoryService` facade
- `src/main.py` — End-to-end demo + `ThreadPoolExecutor` race simulation
- `src/test_inventory.py` — Comprehensive `unittest` suite

---

## 6. Concurrency Invariants, Edge Cases & Extensions

- **Deadlock Prevention:** Multi-SKU reservations always sort target `(warehouse_id, sku_id)` keys lexicographically before acquiring `WarehouseStock.lock`. Lock order is strictly `service._idempotency_lock` (brief lookup/register) -> `reservation.lock` -> sorted `stock.lock`s.
- **Lazy TTL Expiration on Commit:** Even before `expire_stale_reservations()` runs, `commit_reservation()` checks `clock() > reservation.expires_at`; if expired, it transitions the reservation to `EXPIRED`, releases stock back to `available`, and raises `ReservationExpiredError`.
- **Idempotency Replay:** Duplicate `reserve_stock`, `commit_reservation`, or `release_reservation` calls with the same `idempotency_key` return the exact prior `Reservation` state without mutating stock again.
- **Extensions:** Add `TransferOrder` between warehouses, lot/batch expiration dates (FEFO — First Expired, First Out), and backorder queues.
