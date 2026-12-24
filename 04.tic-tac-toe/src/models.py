from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from enums import Symbol


@dataclass(frozen=True)
class Position:
    """Immutable 0-indexed board coordinate."""

    row: int
    col: int


@dataclass(frozen=True)
class Move:
    """Immutable record of a single move."""

    seq: int
    player_id: str
    symbol: Symbol
    position: Position
    timestamp: datetime


@dataclass(frozen=True)
class Player:
    """Immutable player descriptor."""

    player_id: str
    name: str
    symbol: Symbol


class InvalidMoveError(ValueError):
    """Raised when a move violates board or turn invariants."""


class Board:
    """NxN Tic-Tac-Toe board with O(1) win and draw detection."""

    def __init__(self, size: int = 3) -> None:
        if size < 3:
            raise ValueError("Board size must be at least 3.")
        self._size = size
        self._grid: list[list[Optional[Symbol]]] = [
            [None for _ in range(size)] for _ in range(size)
        ]
        self._rows: list[int] = [0] * size
        self._cols: list[int] = [0] * size
        self._diag: int = 0
        self._anti_diag: int = 0
        self._move_count: int = 0

    @property
    def size(self) -> int:
        return self._size

    @property
    def move_count(self) -> int:
        return self._move_count

    def is_within_bounds(self, pos: Position) -> bool:
        return 0 <= pos.row < self._size and 0 <= pos.col < self._size

    def get_cell(self, pos: Position) -> Optional[Symbol]:
        if not self.is_within_bounds(pos):
            raise InvalidMoveError(f"Position {pos} is out of bounds for {self._size}x{self._size} board.")
        return self._grid[pos.row][pos.col]

    def empty_positions(self) -> list[Position]:
        return [
            Position(r, c)
            for r in range(self._size)
            for c in range(self._size)
            if self._grid[r][c] is None
        ]

    def is_full(self) -> bool:
        return self._move_count == self._size * self._size

    def apply_move(self, pos: Position, symbol: Symbol) -> bool:
        """
        Place `symbol` at `pos` and update O(1) counters.
        Returns True if this move wins the game.
        """
        if not self.is_within_bounds(pos):
            raise InvalidMoveError(f"Position ({pos.row}, {pos.col}) is out of bounds.")
        if self._grid[pos.row][pos.col] is not None:
            raise InvalidMoveError(f"Cell ({pos.row}, {pos.col}) is already occupied.")

        self._grid[pos.row][pos.col] = symbol
        self._move_count += 1

        delta = symbol.delta
        self._rows[pos.row] += delta
        self._cols[pos.col] += delta
        if pos.row == pos.col:
            self._diag += delta
        if pos.row + pos.col == self._size - 1:
            self._anti_diag += delta

        target = self._size
        return (
            abs(self._rows[pos.row]) == target
            or abs(self._cols[pos.col]) == target
            or abs(self._diag) == target
            or abs(self._anti_diag) == target
        )

    def revert_move(self, pos: Position, symbol: Symbol) -> None:
        """Revert a previously applied move in O(1) time."""
        if not self.is_within_bounds(pos):
            raise InvalidMoveError(f"Position ({pos.row}, {pos.col}) is out of bounds.")
        if self._grid[pos.row][pos.col] is not symbol:
            raise InvalidMoveError(f"Cannot revert: cell ({pos.row}, {pos.col}) does not hold {symbol.value}.")

        self._grid[pos.row][pos.col] = None
        self._move_count -= 1

        delta = symbol.delta
        self._rows[pos.row] -= delta
        self._cols[pos.col] -= delta
        if pos.row == pos.col:
            self._diag -= delta
        if pos.row + pos.col == self._size - 1:
            self._anti_diag -= delta

    def render(self) -> str:
        """Human-readable ASCII representation of the board."""
        lines = []
        for r in range(self._size):
            row_str = " | ".join(
                cell.value if cell is not None else "." for cell in self._grid[r]
            )
            lines.append(row_str)
        return "\n".join(lines)
