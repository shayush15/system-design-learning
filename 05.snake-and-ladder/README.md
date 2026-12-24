# 05. Snake and Ladder Game

A senior-level System Design & Low-Level Design module for a configurable **Snake and Ladder** game engine featuring cycle-free board validation, pluggable `DiceStrategy`, multi-player turn queues, configurable overshoot rules (`EXACT_ROLL` vs `BOUNCE_BACK`), and thread-safe turn execution.

## Contents

- [hld.md](./hld.md) — High-Level Design (capacity estimation, REST/WS contracts, PostgreSQL/Redis schema, RNG fairness, reconnect & dual-write outbox deep dives)
- [lld.md](./lld.md) — Low-Level Design (45-minute interview flow, cycle-free graph validation, Mermaid UML, Strategy & State invariants)
- `src/` — Dependency-free Python 3.10+ implementation:
  - `enums.py` — `JumpType`, `GameStatus`, `OvershootRule`
  - `models.py` — `Jump`, `Player`, `TurnEvent`, `Board` (with DFS cycle detection)
  - `strategies.py` — `DiceStrategy`, `StandardDiceStrategy`, `SequenceDiceStrategy`
  - `service.py` — `SnakeAndLadderGame`, `GameService` (thread-safe with `RLock` and `deque` turn queue)
  - `main.py` — End-to-end simulation (100-cell board, 3 players, exact-roll & bounce-back)
  - `test_snake_and_ladder.py` — `unittest` suite covering cycle detection, overshoot rules, and concurrency

## Run Locally

```bash
cd src
python -B main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
