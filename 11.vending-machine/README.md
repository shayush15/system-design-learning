# Design Vending Machine (`11.vending-machine`)

Senior-level System Design & Low-Level Design module for an **IoT-Connected Smart Vending Machine** and fleet management platform.

## Contents

- [hld.md](./hld.md) — High-Level Design: fleet capacity estimation, IoT telemetry & remote restock alerts, REST/MQTT contracts, Postgres/Redis schemas, and failure modes.
- [lld.md](./lld.md) — Low-Level Design: State Pattern (`Idle`, `HasMoney`, `Dispensing`, `OutOfStock`), rack inventory tracking, bounded coin/note change-making with insufficient-change rollback, and concurrency locking.
- `src/` — Dependency-free Python 3.10+ implementation:
  - `enums.py` — `MachineStateType`, `CoinNoteDenomination`, domain exceptions (`InsufficientChangeError`, `OutOfStockError`, `InsufficientFundsError`, `InvalidStateError`)
  - `models.py` — `Product`, `RackSlot`, `DispenseReceipt`
  - `inventory.py` — `InventoryManager` for rack-level stock & price management
  - `change_maker.py` — `CashBox` with bounded greedy/backtracking change calculation and atomic rollback
  - `states.py` — `VendingState` interface + `IdleState`, `HasMoneyState`, `DispensingState`, `OutOfStockState`
  - `vending_service.py` — Thread-safe `VendingMachine` orchestrator (`RLock`)
  - `main.py` — End-to-end simulation (purchase with change, insufficient change rollback, refund, out-of-stock transition)
  - `test_vending_machine.py` — `unittest` suite covering state transitions, exact change, insufficient-change rollback, out-of-stock recovery, and concurrent purchases

## Run Locally

```bash
cd 11.vending-machine/src
python -B main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
