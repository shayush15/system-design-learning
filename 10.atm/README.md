# Design ATM (`10.atm`)

Senior-level System Design & Low-Level Design module for an **Automated Teller Machine (ATM)** network and terminal controller.

## Contents

- [hld.md](./hld.md) — High-Level Design: capacity estimation, distributed bank switch architecture, idempotent ledger & Saga rollback on cash jam, REST/ISO-8583 contracts, Postgres/Redis schemas, and failure modes.
- [lld.md](./lld.md) — Low-Level Design: 45-minute interview flow, State Pattern (`Idle`, `CardInserted`, `PinVerified`, `Dispensing`, `OutOfService`), Chain of Responsibility (`2000 -> 500 -> 100` note dispenser), PIN retry lockout, and thread-safe dependency injection.
- `src/` — Dependency-free Python 3.10+ implementation:
  - `enums.py` — `ATMStateType`, `TransactionType`, `TransactionStatus`, `Denomination`, `ErrorCode`
  - `models.py` — `Card`, `Account`, `LedgerEntry`, `CashCassette`, `WithdrawalResult`, `ATMReceipt`
  - `dispenser.py` — Chain of Responsibility cash note dispenser (`NoteDispenserHandler` for 2000/500/100) with dry-run planning & atomic commit/rollback
  - `bank_service.py` — Thread-safe `BankGateway` with idempotency key deduplication, debit/credit rollback, and PIN verification with lockout
  - `states.py` — `ATMState` interface + `IdleState`, `CardInsertedState`, `PinVerifiedState`, `DispensingState`, `OutOfServiceState`
  - `atm_service.py` — `ATMController` orchestrating state transitions, `RLock` concurrency control, and jam recovery
  - `main.py` — End-to-end simulation (withdrawal, PIN lockout, insufficient notes, dispenser jam + ledger rollback)
  - `test_atm.py` — `unittest` suite covering state transitions, CoR note breakdown, idempotency, jam rollback, and concurrent requests

## Run Locally

```bash
cd 10.atm/src
python -B main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
