# Low-Level Design: Snake and Ladder Game Engine

## 1. 45-Minute LLD Interview Flow

1. **Clarify Requirements (5 min)**: Configurable board size, Snakes & Ladders (`Jump`), multi-player turn queue, dice strategy, exact-roll vs bounce-back, cycle-free validation, thread safety.
2. **Core Entities & Value Objects (10 min)**: `Jump`, `Player`, `TurnEvent`, `Board`, `SnakeAndLadderGame`.
3. **Graph Validation & Patterns (10 min)**: Strategy for `DiceStrategy`; DFS cycle detection on `Board` construction; `collections.deque` for O(1) turn rotation.
4. **Turn Execution & Edge Cases (10 min)**: Overshoot handling (`EXACT_ROLL` vs `BOUNCE_BACK`), chained jumps, wrong-turn/post-game guards.
5. **Code & Concurrency (10 min)**: `threading.RLock` around `roll_and_move`, deterministic `SequenceDiceStrategy` for unit tests.

---

## 2. Core Entities, Enums & Invariants

### Enums
- `JumpType`: `SNAKE`, `LADDER`
- `GameStatus`: `WAITING`, `IN_PROGRESS`, `FINISHED`
- `OvershootRule`: `EXACT_ROLL`, `BOUNCE_BACK`

### Key Invariants
1. **Jump Validity**:
   - `Ladder`: `1 <= start < end <= board_size`
   - `Snake`: `1 <= end < start < board_size` (cannot place a snake head on the winning square `board_size` or start at `0`).
   - **Unique Start**: At most one jump may start at any given square.
   - **Cycle-Free**: Following `pos -> jump.end` must terminate in finite steps (validated via 3-color DFS on `Board.__init__`).
2. **Position Bounds**: Every player starts at `0` (off-board) and always satisfies `0 <= pos <= board_size`.
3. **Turn Queue**: `deque` of active `player_id`s; `queue[0]` is always the current player.
4. **Thread Safety**: `roll_and_move` acquires `self._lock` (`threading.RLock`).

---

## 3. UML Class Diagram

```mermaid
classDiagram
    class JumpType {
        <<enumeration>>
        SNAKE
        LADDER
    }
    class OvershootRule {
        <<enumeration>>
        EXACT_ROLL
        BOUNCE_BACK
    }
    class GameStatus {
        <<enumeration>>
        WAITING
        IN_PROGRESS
        FINISHED
    }
    class Jump {
        <<frozen>>
        +int start
        +int end
        +JumpType jump_type
    }
    class Player {
        <<frozen>>
        +str player_id
        +str name
    }
    class TurnEvent {
        <<frozen>>
        +int turn_seq
        +str player_id
        +int dice_roll
        +int from_pos
        +int landed_pos
        +int final_pos
        +tuple jumps_triggered
        +datetime timestamp
    }
    class Board {
        -int _size
        -dict _jumps
        +resolve_position(pos) tuple
        -_validate_no_cycles() void
    }
    class DiceStrategy {
        <<interface>>
        +roll() int
    }
    class StandardDiceStrategy {
        +int num_dice
        +int sides
        +roll() int
    }
    class SequenceDiceStrategy {
        +roll() int
    }
    class SnakeAndLadderGame {
        -Board _board
        -DiceStrategy _dice
        -deque _turn_queue
        -dict _positions
        -RLock _lock
        +roll_and_move(player_id) TurnEvent
    }

    DiceStrategy <|.. StandardDiceStrategy
    DiceStrategy <|.. SequenceDiceStrategy
    Board o-- Jump
    SnakeAndLadderGame *-- Board
    SnakeAndLadderGame --> DiceStrategy
    SnakeAndLadderGame o-- TurnEvent
```

---

## 4. Design Patterns & Why

| Pattern | Where Used | Why (Tradeoffs) |
|---|---|---|
| **Strategy** | `DiceStrategy` (`StandardDiceStrategy`, `SequenceDiceStrategy`) | Decouples randomness from game rules; makes edge-case testing (exact roll, bounce-back, chained jumps) 100% deterministic. |
| **Immutable Value Objects** | `Jump`, `Player`, `TurnEvent` (`@dataclass(frozen=True)`) | Eliminates accidental mutation in multi-threaded turn logs and replay history. |
| **Dependency Injection** | `SnakeAndLadderGame` accepts `Board` and `DiceStrategy` | Avoids global RNG singletons; each game instance has isolated state and dice. |

---

## 5. Runnable Code Layout

```text
src/
├── enums.py                  # JumpType, GameStatus, OvershootRule
├── models.py                 # Jump, Player, TurnEvent, Board (with DFS cycle check)
├── strategies.py             # DiceStrategy, StandardDiceStrategy, SequenceDiceStrategy
├── service.py                # SnakeAndLadderGame, GameService (RLock + deque)
├── main.py                   # End-to-end 100-cell simulation & bounce-back demo
└── test_snake_and_ladder.py  # Cycle detection, overshoot rules, and concurrency tests
```

---

## 6. Concurrency Invariants, Edge Cases & Extensions

### Concurrency
- Per-game `threading.RLock` ensures two threads calling `roll_and_move` concurrently cannot corrupt `positions` or `turn_queue`; the out-of-turn thread fails cleanly with `InvalidTurnError`.

### Edge Cases Handled
- **Cycle Detection**: `Board` runs DFS at construction time and raises `InvalidBoardError` on any cycle (e.g., `5 -> 20 -> 5`).
- **Bounce-Back into a Snake/Ladder**: If a player at `98` on a `100`-cell board rolls `5` under `BOUNCE_BACK`, they land on `100 - (103 - 100) = 97`; if `97` has a snake, `resolve_position(97)` still applies!
- **Exact Roll**: Under `EXACT_ROLL`, overshooting `board_size` keeps the player at `from_pos` and rotates the turn.

### Future Extensions
- **Extra Turn on Rolling 6**: Pass `extra_turn_on_max: bool = False` to `SnakeAndLadderGame` (skip `turn_queue.rotate(-1)` when `roll == 6` and game is still `IN_PROGRESS`, with a 3-consecutive-6 forfeit guard).
