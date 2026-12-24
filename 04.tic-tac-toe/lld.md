# Low-Level Design: NxN Tic-Tac-Toe Engine

## 1. 45-Minute LLD Interview Flow

1. **Clarify Scope (5 min)**: NxN board, 2 players (`X` and `O`), O(1) win detection, draw detection, undo/replay, Human + AI strategies, thread safety.
2. **Identify Core Entities & Invariants (10 min)**: `Board`, `Player`, `Move`, `Position`, `TicTacToeGame`, `PlaceMarkCommand`.
3. **Design Patterns & Interfaces (10 min)**: Strategy for player move selection (`MoveStrategy`), Command for reversible moves & replay (`GameCommand`).
4. **Walk Through O(1) Win Detection & Concurrency (10 min)**: Signed `+1 / -1` counters for `rows[N]`, `cols[N]`, `diag`, `anti_diag`; `RLock` protecting state transitions.
5. **Code & Edge Cases (10 min)**: Undoing a winning/draw move, out-of-bounds, occupied cell, wrong turn, replay reconstruction.

---

## 2. Core Entities, Enums & Invariants

### Enums
- `Symbol`: `X` (value `+1`), `O` (value `-1`)
- `GameStatus`: `IN_PROGRESS`, `WON`, `DRAW`, `CANCELLED`

### Value Objects & Entities
- `Position(row: int, col: int)`: Frozen dataclass; `0 <= row < N` and `0 <= col < N`.
- `Player(player_id: str, name: str, symbol: Symbol, strategy: Optional[MoveStrategy])`: Immutable identity + symbol.
- `Move(seq: int, player_id: str, symbol: Symbol, position: Position, timestamp: datetime)`: Immutable audit record.
- `Board(size: int)`: Owns `grid[N][N]` plus O(1) counters (`rows`, `cols`, `diag`, `anti_diag`, `move_count`).

### Key Invariants
1. **Turn Alternating**: `current_turn` strictly alternates `X -> O -> X` on valid moves and reverses on `undo()`.
2. **Counter Consistency**: Every `apply_move(r, c, symbol)` adds `symbol.delta` (`+1` or `-1`) to `rows[r]`, `cols[c]`, and diagonals if `r == c` / `r + c == N - 1`. `revert_move(r, c, symbol)` subtracts the exact same delta.
3. **Terminal State Lock**: Once `status` is `WON` or `DRAW`, no new moves are accepted unless `undo()` reverts the terminal move.
4. **Thread Safety**: All public mutations on `TicTacToeGame` acquire `self._lock` (`threading.RLock`).

---

## 3. UML Class Diagram

```mermaid
classDiagram
    class Symbol {
        <<enumeration>>
        X
        O
        +delta() int
    }
    class GameStatus {
        <<enumeration>>
        IN_PROGRESS
        WON
        DRAW
        CANCELLED
    }
    class Position {
        <<frozen>>
        +int row
        +int col
    }
    class Move {
        <<frozen>>
        +int seq
        +str player_id
        +Symbol symbol
        +Position position
        +datetime timestamp
    }
    class Board {
        -int _size
        -list grid
        -list rows
        -list cols
        -int diag
        -int anti_diag
        -int move_count
        +apply_move(pos, symbol) bool
        +revert_move(pos, symbol) void
        +is_full() bool
    }
    class MoveStrategy {
        <<interface>>
        +choose_move(board, symbol) Position
    }
    class MinimaxAIStrategy {
        +int max_depth
        +choose_move(board, symbol) Position
    }
    class GameCommand {
        <<interface>>
        +execute() Move
        +undo() void
    }
    class PlaceMarkCommand {
        -TicTacToeGame _game
        -str _player_id
        -Position _pos
        +execute() Move
        +undo() void
    }
    class TicTacToeGame {
        -Board _board
        -RLock _lock
        -list _history
        +make_move(player_id, pos) Move
        +undo() Move
        +replay() list~BoardSnapshot~
    }

    MoveStrategy <|.. MinimaxAIStrategy
    GameCommand <|.. PlaceMarkCommand
    TicTacToeGame *-- Board
    TicTacToeGame o-- Move
    PlaceMarkCommand --> TicTacToeGame
```

---

## 4. Design Patterns & Why

| Pattern | Where Used | Why (Tradeoffs) |
|---|---|---|
| **Strategy** | `MoveStrategy` (`RandomAIStrategy`, `MinimaxAIStrategy`) | Decouples move-selection algorithm from game rules. Easy to add MCTS or RL bots without modifying `TicTacToeGame`. |
| **Command** | `GameCommand` / `PlaceMarkCommand` | Encapsulates move execution and reversal (`undo()`), keeping history uniform. Slightly more object allocation per move, negligible at game scale. |
| **Dependency Injection** | `TicTacToeGame` receives `Board` / `players` / `GameService` | Avoids global mutable Singletons; makes unit testing with deterministic seeds or mock strategies trivial. |

---

## 5. Runnable Code Layout

```text
src/
├── enums.py             # Symbol (+1/-1 delta), GameStatus
├── models.py            # Position, Move, Player, Board (O(1) win detection)
├── strategies.py        # MoveStrategy, RandomAIStrategy, MinimaxAIStrategy
├── commands.py          # GameCommand, PlaceMarkCommand
├── service.py           # TicTacToeGame, GameService (RLock thread-safe)
├── main.py              # End-to-end CLI simulation (3x3 AI, undo/replay, 4x4)
└── test_tic_tac_toe.py  # Comprehensive unit & concurrency test suite
```

---

## 6. Concurrency Invariants, Edge Cases & Extensions

### Concurrency
- `TicTacToeGame` uses a per-game `threading.RLock` so concurrent `make_move` calls on the same match are serialized without blocking other matches in `GameService`.
- `GameService` uses a separate registry lock only for creating/fetching game instances.

### Edge Cases Handled
- **Undoing a Winning/Draw Move**: `undo()` pops the last `PlaceMarkCommand`, decrements O(1) counters, clears `winner`, and restores `status = IN_PROGRESS` and `current_turn`.
- **O(1) Win Detection**: `abs(rows[r]) == N or abs(cols[c]) == N or abs(diag) == N or abs(anti_diag) == N`.
- **Large N AI**: `MinimaxAIStrategy` uses Alpha-Beta pruning with a configurable `max_depth` so `N >= 4` stays responsive.

### Future Extensions
- **K-in-a-row on MxN**: Replace scalar `rows/cols` counters with sliding-window line checks around `(r, c)`.
- **Timed Matches**: Inject a `Clock` abstraction and track per-player remaining milliseconds.
