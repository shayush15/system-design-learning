# 04. Tic-Tac-Toe (NxN Real-Time & Turn-Based Game Engine)

A senior-level System Design & Low-Level Design module for an **NxN Tic-Tac-Toe** platform supporting O(1) win detection, undo/replay via the Command pattern, pluggable Human/AI player strategies, and thread-safe turn validation.

## Contents

- [hld.md](./hld.md) — High-Level Design (capacity estimation, REST + WebSocket APIs, PostgreSQL/Redis schema, optimistic UI & concurrency deep dives)
- [lld.md](./lld.md) — Low-Level Design (45-minute interview flow, invariants, Mermaid UML, Command & Strategy patterns, concurrency model)
- `src/` — Dependency-free Python 3.10+ implementation:
  - `enums.py` — `Symbol`, `GameStatus`
  - `models.py` — `Position`, `Move`, `Player`, `Board` (with O(1) row/col/diagonal counters)
  - `strategies.py` — `MoveStrategy`, `RandomAIStrategy`, `MinimaxAIStrategy`
  - `commands.py` — `GameCommand`, `PlaceMarkCommand`
  - `service.py` — `TicTacToeGame`, `GameService` (thread-safe with `RLock`)
  - `main.py` — End-to-end simulation (3x3 AI vs AI, undo & replay, 4x4 game)
  - `test_tic_tac_toe.py` — `unittest` suite including concurrency tests

## Run Locally

```bash
cd src
python -B main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
