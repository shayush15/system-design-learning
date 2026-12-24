# 27. Splitwise (Expense Sharing)

High-Level Design (HLD), Low-Level Design (LLD), and runnable, thread-safe Python code for **Splitwise** supporting Equal, Exact, and Percentage splits using `Decimal` penny-exact arithmetic, Net Balance tracking, and **Debt Simplification** (greedy min-cash-flow).

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (Postgres `NUMERIC(12,2)` ledger, idempotent expense creation, async balance recalculation, React split-input validation)
- [`lld.md`](lld.md) — Senior LLD guide (UML diagram, `SplitStrategy` Equal/Exact/Percent, `simplify_debts` algorithm, penny-remainder distribution)
- `src/` — Runnable Python 3.10+ implementation + tests (`enums.py`, `models.py`, `splits.py`, `service.py`, `main.py`, `test_splitwise.py`)

## Run Locally
```bash
cd "27.splitwise/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
