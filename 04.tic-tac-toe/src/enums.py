from enum import Enum


class Symbol(Enum):
    """Player mark on the Tic-Tac-Toe board."""

    X = "X"
    O = "O"

    @property
    def delta(self) -> int:
        """Signed increment used for O(1) row/col/diagonal win detection."""
        return 1 if self is Symbol.X else -1

    @property
    def opponent(self) -> "Symbol":
        return Symbol.O if self is Symbol.X else Symbol.X


class GameStatus(Enum):
    """Lifecycle status of a Tic-Tac-Toe match."""

    IN_PROGRESS = "IN_PROGRESS"
    WON = "WON"
    DRAW = "DRAW"
    CANCELLED = "CANCELLED"
