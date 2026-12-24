# 21. Cricinfo (Live Cricket Scoring)

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for **Cricinfo** supporting Matches, Innings, Overs, Ball-by-Ball events, Wickets/Extras, and real-time Observer scoreboard updates.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (50M+ concurrent spectators during World Cup finals, SSE/WebSocket fan-out, CDN-cached scorecards, Redis live state)
- [`lld.md`](lld.md) — Senior LLD guide (UML diagram, Ball-by-Ball event model, Observer scoreboard)
- `src/` — Runnable Python 3.10+ implementation + tests (`enums.py`, `models.py`, `service.py`, `main.py`, `test_cricinfo.py`)

## Run Locally
```bash
cd "21.cricinfo/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
