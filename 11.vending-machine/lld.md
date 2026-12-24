# Low-Level Design: Vending Machine

## 1. 45-Minute LLD Interview Flow

1. **0–5 min:** Clarify supported denominations, rack codes (`A1`, `B2`), change-making constraints, and refund behavior.
2. **5–12 min:** Define `VendingState` (`Idle`, `HasMoney`, `Dispensing`, `OutOfStock`), `Product`, `RackSlot`, and `CashBox`.
3. **12–25 min:** Design State Pattern transitions + two-phase change calculation (`plan_change` before mutating `CashBox` or `RackSlot`).
4. **25–38 min:** Implement `VendingMachine` with `RLock`, `InventoryManager`, and `CashBox`.
5. **38–45 min:** Test insufficient change rollback, last-item purchase transitioning to `OutOfStock`, refund/cancel, and concurrent purchases.

---

## 2. Core Entities, Enums & Invariants

- **Enums:** `MachineStateType` (`IDLE`, `HAS_MONEY`, `DISPENSING`, `OUT_OF_STOCK`), `Denomination` (`100`, `50`, `20`, `10`, `5`, `1` using `Decimal` values).
- **Invariants:**
  - `RackSlot.quantity >= 0` and `<= RackSlot.capacity`.
  - `VendingMachine.inserted_amount >= Decimal("0.00")`.
  - If `InventoryManager.total_items() == 0`, machine transitions to `OutOfStockState` and rejects coin insertion until restocked.
  - Change is never partially dispensed: either exact change is available and committed, or the transaction is rolled back and inserted money is returned.

---

## 3. UML Class Diagram

```mermaid
classDiagram
    class VendingMachine {
        -VendingState _state
        -InventoryManager _inventory
        -CashBox _cash_box
        -Decimal _inserted_amount
        -RLock _lock
        +insert_money(denom)
        +select_product(rack_code)
        +cancel_and_refund()
        +restock(rack_code, qty)
    }

    class VendingState {
        <<interface>>
        +insert_money(ctx, denom)
        +select_product(ctx, rack_code)
        +cancel_and_refund(ctx)
        +restock(ctx, rack_code, qty)
    }

    class IdleState
    class HasMoneyState
    class DispensingState
    class OutOfStockState

    VendingState <|.. IdleState
    VendingState <|.. HasMoneyState
    VendingState <|.. DispensingState
    VendingState <|.. OutOfStockState
    VendingMachine --> VendingState
    VendingMachine --> InventoryManager
    VendingMachine --> CashBox
```

---

## 4. Design Patterns & Why

1. **State Pattern (`VendingState`):**
   - *Why:* Separates `Idle` (waiting for money), `HasMoney` (accumulating balance & allowing selection/refund), `Dispensing` (atomic dispense), and `OutOfStock` (only `restock()` allowed).
   - *Tradeoff:* Cleanly isolates state-specific validation instead of scattering `if self.state == ...` across every method.
2. **Two-Phase Commit / Dry-Run in `CashBox`:**
   - *Why:* We must not deduct rack stock or accept the customer's inserted coins into the cash box unless we *prove* exact change can be returned. Bounded backtracking computes change on a read-only view first, then commits atomically.
3. **Dependency Injection:**
   - *Why:* `InventoryManager` and `CashBox` are injected into `VendingMachine`, enabling isolated tests for empty cash boxes and multi-machine simulations.

---

## 5. Runnable Code Layout

- `src/enums.py` — `MachineStateType`, `Denomination`, exceptions.
- `src/models.py` — `Product`, `RackSlot`, `DispenseReceipt`.
- `src/inventory.py` — `InventoryManager`.
- `src/change_maker.py` — `CashBox` with bounded backtracking change-maker.
- `src/states.py` — `VendingState` and concrete states.
- `src/vending_service.py` — `VendingMachine` with `RLock`.
- `src/main.py` — End-to-end simulation.
- `src/test_vending_machine.py` — `unittest` suite.

---

## 6. Concurrency Invariants, Edge Cases & Extensions

- **Thread Safety:** `VendingMachine` guards all public methods with `threading.RLock()` so concurrent callers cannot interleave `insert_money` and `select_product` mid-dispense.
- **Edge Cases:**
  - Selecting a sold-out rack while other racks still have stock raises `OutOfStockError` without losing inserted money.
  - Purchasing the very last item in the entire machine automatically transitions the machine to `OutOfStockState`.
  - Insufficient change rolls back inserted coins/notes and returns the full inserted amount.
