from dataclasses import dataclass
from typing import Optional, TYPE_CHECKING
from enums import Color, PieceType

if TYPE_CHECKING:
    from pieces import Piece


@dataclass(frozen=True)
class Position:
    row: int  # 0 (rank 1, White back rank) to 7 (rank 8, Black back rank)
    col: int  # 0 (a-file) to 7 (h-file)

    def __post_init__(self) -> None:
        if not (0 <= self.row < 8 and 0 <= self.col < 8):
            raise ValueError(f"Position out of bounds: ({self.row}, {self.col})")

    @classmethod
    def from_algebraic(cls, square: str) -> "Position":
        s = square.strip().lower()
        if len(s) != 2 or s[0] not in "abcdefgh" or s[1] not in "12345678":
            raise ValueError(f"Invalid algebraic square: {square!r}")
        return cls(row=int(s[1]) - 1, col=ord(s[0]) - ord("a"))

    def to_algebraic(self) -> str:
        return f"{chr(ord('a') + self.col)}{self.row + 1}"


@dataclass(frozen=True)
class Player:
    name: str
    color: Color


@dataclass
class MoveRecord:
    from_pos: Position
    to_pos: Position
    moved_piece: "Piece"
    captured_piece: Optional["Piece"] = None
    prev_has_moved: bool = False
    promoted_from: Optional["Piece"] = None
    castling_rook_from: Optional[Position] = None
    castling_rook_to: Optional[Position] = None
    castling_rook_prev_moved: bool = False
