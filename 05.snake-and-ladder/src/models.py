from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, Optional

from enums import JumpType


class InvalidBoardError(ValueError):
    """Raised when board configuration or jump placement is invalid or cyclic."""


class InvalidTurnError(ValueError):
    """Raised when a player attempts an invalid or out-of-turn action."""


@dataclass(frozen=True)
class Jump:
    """Immutable Snake or Ladder connecting two squares."""

    start: int
    end: int
    jump_type: JumpType

    def __post_init__(self) -> None:
        if self.jump_type is JumpType.LADDER and self.start >= self.end:
            raise InvalidBoardError(
                f"Ladder must go up: start ({self.start}) < end ({self.end})."
            )
        if self.jump_type is JumpType.SNAKE and self.start <= self.end:
            raise InvalidBoardError(
                f"Snake must go down: start ({self.start}) > end ({self.end})."
            )


@dataclass(frozen=True)
class Player:
    """Immutable player descriptor."""

    player_id: str
    name: str


@dataclass(frozen=True)
class TurnEvent:
    """Immutable audit record of a single turn."""

    turn_seq: int
    player_id: str
    dice_roll: int
    from_pos: int
    landed_pos: int
    final_pos: int
    jumps_triggered: tuple[Jump, ...]
    timestamp: datetime


class Board:
    """Configurable Snake and Ladder board with cycle-free jump validation."""

    def __init__(self, size: int = 100, jumps: Optional[Iterable[Jump]] = None) -> None:
        if size < 10:
            raise InvalidBoardError("Board size must be at least 10.")
        self._size = size
        self._jumps: dict[int, Jump] = {}

        if jumps:
            for jump in jumps:
                self._add_jump(jump)
            self._validate_no_cycles()

    @property
    def size(self) -> int:
        return self._size

    def get_jump(self, pos: int) -> Optional[Jump]:
        return self._jumps.get(pos)

    def _add_jump(self, jump: Jump) -> None:
        if not (1 <= jump.start < self._size):
            raise InvalidBoardError(
                f"Jump start ({jump.start}) must be in [1, {self._size - 1}]."
            )
        if not (1 <= jump.end <= self._size):
            raise InvalidBoardError(
                f"Jump end ({jump.end}) must be in [1, {self._size}]."
            )
        if jump.start in self._jumps:
            raise InvalidBoardError(
                f"Square {jump.start} already has a jump starting at it."
            )
        self._jumps[jump.start] = jump

    def _validate_no_cycles(self) -> None:
        """Verify using 3-color DFS that no jump chain forms a cycle."""
        # 0 = unvisited, 1 = visiting, 2 = visited
        state: dict[int, int] = {}

        for start_pos in self._jumps:
            if state.get(start_pos, 0) == 2:
                continue
            curr: Optional[int] = start_pos
            path: list[int] = []
            while curr is not None and curr in self._jumps:
                curr_state = state.get(curr, 0)
                if curr_state == 1:
                    raise InvalidBoardError(
                        f"Cycle detected in board jumps involving square {curr}."
                    )
                if curr_state == 2:
                    break
                state[curr] = 1
                path.append(curr)
                curr = self._jumps[curr].end

            for node in path:
                state[node] = 2

    def resolve_position(self, pos: int) -> tuple[int, tuple[Jump, ...]]:
        """Follow any snakes/ladders from `pos` and return (final_pos, jumps_triggered)."""
        triggered: list[Jump] = []
        curr = pos
        while curr in self._jumps:
            jump = self._jumps[curr]
            triggered.append(jump)
            curr = jump.end
        return curr, tuple(triggered)
