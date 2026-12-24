# Chess Game — Low-Level Design (LLD)

## 1. 45-Minute LLD Interview Flow
1. **Clarify Scope:** 8x8 standard chess, legal move rules, king-in-check filtering, checkmate/stalemate, castling, pawn promotion, undo.
2. **Core Entities:** `Color`, `PieceType`, `GameStatus`, `Position`, `Move`, `Player`, `Piece` (6 subclasses), `Board`, `ChessGame`.
3. **UML Class Diagram.**
4. **Design Patterns:** Polymorphism (`Piece.pseudo_legal_moves`), Command (`Move` snapshot for `undo()`), Strategy (human/bot player or evaluator), Facade (`ChessGame`).
5. **Edge Cases & Concurrency:** Pinning (moving piece exposes king), castling through check, thread-safe turn lock.

---

## 2. Core Entities, Enums & Invariants
- `Color` (`WHITE`, `BLACK`), `PieceType` (`KING`, `QUEEN`, `ROOK`, `BISHOP`, `KNIGHT`, `PAWN`), `GameStatus` (`ACTIVE`, `CHECK`, `CHECKMATE`, `STALEMATE`, `RESIGNED`).
- **Invariant:** No move is legal if it leaves the moving player's own King in check.
- **Invariant:** Castling is only legal if King and Rook haven't moved, squares between are empty, and King does not start in, pass through, or land in check.

---

## 3. UML Class Diagram

```mermaid
classDiagram
    direction LR
    class ChessGame {
        -Board _board
        -Color _turn
        -GameStatus _status
        -list~MoveRecord~ _history
        +make_move(from_pos, to_pos, promotion) MoveRecord
        +undo_last_move() MoveRecord
        +legal_moves_from(pos) list~Position~
    }
    class Board {
        -dict~Position, Piece~ _grid
        +get_piece(Position) Piece
        +is_in_check(Color) bool
        +legal_moves(Position) list~Position~
        +apply_move(Position, Position, PieceType) MoveRecord
        +revert_move(MoveRecord)
    }
    class Piece {
        <<abstract>>
        +Color color
        +PieceType piece_type
        +bool has_moved
        +pseudo_legal_moves(Board, Position) list~Position~
    }
    ChessGame *-- Board : owns
    Board o-- Piece : places
    Piece <|-- King
    Piece <|-- Queen
    Piece <|-- Rook
    Piece <|-- Bishop
    Piece <|-- Knight
    Piece <|-- Pawn
```

---

## 4. Design Patterns & Why
- **Polymorphism (`Piece`):** Each piece computes its own geometric `pseudo_legal_moves()` without a giant `switch(piece.type)` in `Board`.
- **Command / Memento (`MoveRecord`):** Captures moved piece, captured piece, `prev_has_moved`, castling rook move, and promotion so `undo_last_move()` is exact and O(1).
- **Template / Guard Filtering:** `Board.legal_moves()` filters `pseudo_legal_moves()` by simulating each move and rejecting any that leave the King in check.

---

## 5. Runnable Code Layout (`06.chess-game/src/`)
- [`src/enums.py`](src/enums.py) — `Color`, `PieceType`, `GameStatus`
- [`src/models.py`](src/models.py) — `Position`, `Player`, `MoveRecord`
- [`src/pieces.py`](src/pieces.py) — `Piece` ABC and all 6 pieces
- [`src/board.py`](src/board.py) — `Board` with check, castling, promotion, and revert
- [`src/game.py`](src/game.py) — Thread-safe `ChessGame` facade
- [`src/main.py`](src/main.py) — Fool's Mate + undo demo
- [`src/test_chess.py`](src/test_chess.py) — `unittest` suite

---

## 6. Concurrency Invariants, Edge Cases & Extensions
- `ChessGame._lock` serializes `make_move` / `undo_last_move` so concurrent requests cannot double-move on the same turn.
- **Edge cases covered:** Pinned pieces cannot expose King; castling blocked if King is in check or passes through check; Pawn promotion; Checkmate vs Stalemate distinction.
- **Extensions:** En passant, 50-move rule, threefold repetition (Zobrist hashing).
