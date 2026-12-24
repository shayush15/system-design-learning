from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Optional

from models import Move, Position

if TYPE_CHECKING:
    from service import TicTacToeGame


class GameCommand(ABC):
    """Command abstraction supporting reversible game actions."""

    @abstractmethod
    def execute(self) -> Move:
        """Apply the command and return the resulting Move."""

    @abstractmethod
    def undo(self) -> None:
        """Revert the command's effect."""


class PlaceMarkCommand(GameCommand):
    """Concrete Command that places and optionally reverts a player's mark."""

    def __init__(self, game: "TicTacToeGame", player_id: str, position: Position) -> None:
        self._game = game
        self._player_id = player_id
        self._position = position
        self._executed_move: Optional[Move] = None

    @property
    def move(self) -> Optional[Move]:
        return self._executed_move

    def execute(self) -> Move:
        self._executed_move = self._game._apply_move_internal(self._player_id, self._position)
        return self._executed_move

    def undo(self) -> None:
        if self._executed_move is None:
            raise RuntimeError("Cannot undo a command that has not been executed.")
        self._game._revert_move_internal(self._executed_move)
        self._executed_move = None
