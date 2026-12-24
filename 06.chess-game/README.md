# 06. Chess Game

High-Level Design (HLD), Low-Level Design (LLD), and runnable, thread-safe Python code for a **Chess Game** supporting full piece movement rules, check/checkmate/stalemate detection, castling, pawn promotion, and Command-pattern undo.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (capacity math, WebSocket match server, Redis match state, Postgres PGN archive, anti-cheat/clock sync, React board UX)
- [`lld.md`](lld.md) — Senior LLD guide (UML diagram, Piece polymorphism, Command undo, check/checkmate invariant, edge cases)
- `src/` — Runnable, dependency-free Python 3.10+ implementation + tests:
  - [`enums.py`](src/enums.py) — `Color`, `PieceType`, `GameStatus`
  - [`models.py`](src/models.py) — `Position`, `Move`, `Player`
  - [`pieces.py`](src/pieces.py) — `Piece` ABC + `King`, `Queen`, `Rook`, `Bishop`, `Knight`, `Pawn`
  - [`board.py`](src/board.py) — `Board` (8x8 grid, legal move validation, king-safety filter, castling, promotion)
  - [`game.py`](src/game.py) — `ChessGame` (thread-safe turns, Command move history + undo, checkmate/stalemate)
  - [`main.py`](src/main.py) — Fool's Mate + undo simulation
  - [`test_chess.py`](src/test_chess.py) — `unittest` suite

## Run Locally
```bash
cd "06.chess-game/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
