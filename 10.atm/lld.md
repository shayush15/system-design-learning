# Low-Level Design: ATM System

## 1. 45-Minute LLD Interview Flow

1. **0–5 min (Clarify Scope):** Single ATM terminal controller + in-memory `BankGateway` with idempotency, PIN lockout (3 tries), note denominations (`2000`, `500`, `100`), and hardware jam rollback.
2. **5–12 min (Core Entities & States):** Identify `ATMState` lifecycle (`Idle -> CardInserted -> PinVerified -> Dispensing -> Idle`, plus `OutOfService`), `Card`, `Account`, `CashCassette`, `LedgerEntry`.
3. **12–25 min (Patterns & Class Design):**
   - **State Pattern** for ATM lifecycle so invalid operations (e.g., `withdraw()` in `IdleState`) fail fast with explicit domain errors.
   - **Chain of Responsibility** for `NoteDispenserHandler` (`2000 -> 500 -> 100`) with two-phase `can_dispense()` dry-run before mutating cassette counts.
4. **25–38 min (Implementation):** Thread-safe `ATMController` (`RLock`), idempotent `BankGateway.debit()`, and rollback on `DispenserJamError`.
5. **38–45 min (Edge Cases & Tests):** Concurrent withdrawal attempts, exact-change unavailability (`350` cannot be dispensed with `2000/500/100`), PIN lockout, and jam recovery.

---

## 2. Core Entities, Enums & Invariants

- **Enums:** `ATMStateType`, `TransactionType` (`DEBIT`, `REVERSAL`), `TransactionStatus` (`AUTHORIZED`, `COMPLETED`, `REVERSED`), `Denomination` (`2000`, `500`, `100`).
- **Invariants:**
  - `Account.balance >= Decimal("0.00")` at all times.
  - A card with `failed_pin_attempts >= 3` is permanently locked until bank admin reset.
  - `DispensingState` must always return to `IdleState` (card ejected) or `OutOfServiceState` (on hardware jam)—never stay stuck in `DispensingState`.
  - Cash cassette counts are never negative; dry-run planning precedes physical dispense.

---

## 3. UML Class Diagram

```mermaid
classDiagram
    class ATMController {
        -ATMState _state
        -BankGateway _bank
        -NoteDispenserHandler _dispenser
        -RLock _lock
        +insert_card(card_number)
        +enter_pin(pin)
        +withdraw(amount, idempotency_key)
        +eject_card()
    }

    class ATMState {
        <<interface>>
        +insert_card(ctx, card_number)
        +enter_pin(ctx, pin)
        +check_balance(ctx)
        +withdraw(ctx, amount, idempotency_key)
        +eject_card(ctx)
    }

    class IdleState
    class CardInsertedState
    class PinVerifiedState
    class DispensingState
    class OutOfServiceState

    ATMState <|.. IdleState
    ATMState <|.. CardInsertedState
    ATMState <|.. PinVerifiedState
    ATMState <|.. DispensingState
    ATMState <|.. OutOfServiceState
    ATMController --> ATMState

    class NoteDispenserHandler {
        <<abstract>>
        -NoteDispenserHandler _next
        +plan(amount, plan_out) Decimal
        +commit(plan)
    }
    NoteDispenserHandler --> NoteDispenserHandler : next
```

---

## 4. Design Patterns & Why

1. **State Pattern (`ATMState`):**
   - *Why:* An ATM has strict modal behavior—`withdraw()` is illegal before PIN verification, and `insert_card()` is illegal while a card is already inserted. Encoding this as polymorphic state classes eliminates nested `if/elif` chains across every method and makes state transitions explicit and testable.
   - *Tradeoff:* Slightly more boilerplate (5 small state classes) vs. a single `match` block, but scales cleanly when adding `MaintenanceState` or `DepositState`.
2. **Chain of Responsibility (`NoteDispenserHandler`):**
   - *Why:* Each cassette (`2000 -> 500 -> 100`) only knows its own denomination and count. Splitting planning (`plan()`) from physical actuation (`commit()`) lets us verify exact change *before* debiting the bank account.
   - *Tradeoff:* Greedy CoR assumes canonical denominations (`2000, 500, 100` where each is a multiple or greedy-safe).
3. **Dependency Injection (over Singleton):**
   - *Why:* Injecting `BankGateway` and `NoteDispenserHandler` into `ATMController` allows deterministic unit testing (e.g., injecting a fault-injecting dispenser to test jam rollback) and running multiple independent ATM instances in-process.

---

## 5. Runnable Code Layout

- `src/enums.py` — Domain enums and custom exceptions (`ATMError`, `InvalidStateError`, `DispenserJamError`, `CardLockedError`).
- `src/models.py` — `Card`, `Account`, `LedgerEntry`, `CashCassette`, `ATMReceipt`.
- `src/dispenser.py` — Chain of Responsibility `NoteDispenserHandler` + `CashDispenser` facade.
- `src/bank_service.py` — Thread-safe `BankGateway` with PIN lockout, idempotent debit, and reversal.
- `src/states.py` — `ATMState` and concrete states (`Idle`, `CardInserted`, `PinVerified`, `Dispensing`, `OutOfService`).
- `src/atm_service.py` — `ATMController` coordinating state, bank gateway, and dispenser under `RLock`.
- `src/main.py` — End-to-end CLI demo.
- `src/test_atm.py` — Comprehensive `unittest` suite.

---

## 6. Concurrency Invariants, Edge Cases & Extensions

- **Thread Safety:** `ATMController` uses `threading.RLock()` so concurrent API calls to the same physical terminal serialize cleanly; `BankGateway` uses its own `threading.Lock()` to protect account balances and idempotency maps.
- **Edge Cases Handled:**
  - Non-multiple of 100 withdrawal (e.g., `250`) rejected before calling bank.
  - Exact change unavailable (e.g., `500` requested when only `2000` notes remain) rejected before debit.
  - Duplicate `idempotency_key` on retry returns cached `LedgerEntry` without double debit.
  - Dispenser jam mid-dispense triggers automatic `BankGateway.reverse()` and moves ATM to `OutOfServiceState`.
