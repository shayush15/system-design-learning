from abc import ABC, abstractmethod
from typing import TYPE_CHECKING
from enums import Color, PieceType
from models import Position

if TYPE_CHECKING:
    from board import Board


class Piece(ABC):
    def __init__(self, color: Color, piece_type: PieceType):
        self.color = color
        self.piece_type = piece_type
        self.has_moved = False

    @abstractmethod
    def pseudo_legal_moves(self, board: "Board", pos: Position) -> list[Position]:
        """Returns geometric moves ignoring whether the move leaves own King in check."""

    def _ray_moves(self, board: "Board", pos: Position, directions: tuple[tuple[int, int], ...]) -> list[Position]:
        moves: list[Position] = []
        for dr, dc in directions:
            r, c = pos.row + dr, pos.col + dc
            while 0 <= r < 8 and 0 <= c < 8:
                target = Position(r, c)
                occupant = board.get_piece(target)
                if occupant is None:
                    moves.append(target)
                else:
                    if occupant.color != self.color:
                        moves.append(target)
                    break
                r += dr
                c += dc
        return moves


class King(Piece):
    def __init__(self, color: Color):
        super().__init__(color, PieceType.KING)

    def pseudo_legal_moves(self, board: "Board", pos: Position) -> list[Position]:
        moves: list[Position] = []
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                r, c = pos.row + dr, pos.col + dc
                if 0 <= r < 8 and 0 <= c < 8:
                    target = Position(r, c)
                    occ = board.get_piece(target)
                    if occ is None or occ.color != self.color:
                        moves.append(target)
        # Castling candidates (king safety checked in Board.legal_moves)
        if not self.has_moved and pos.col == 4:
            for rook_col, target_col, empty_cols in (
                (7, 6, (5, 6)),
                (0, 2, (1, 2, 3)),
            ):
                rook = board.get_piece(Position(pos.row, rook_col))
                if rook and rook.piece_type == PieceType.ROOK and rook.color == self.color and not rook.has_moved:
                    if all(board.get_piece(Position(pos.row, c)) is None for c in empty_cols):
                        moves.append(Position(pos.row, target_col))
        return moves


class Queen(Piece):
    def __init__(self, color: Color):
        super().__init__(color, PieceType.QUEEN)

    def pseudo_legal_moves(self, board: "Board", pos: Position) -> list[Position]:
        return self._ray_moves(
            board,
            pos,
            ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)),
        )


class Rook(Piece):
    def __init__(self, color: Color):
        super().__init__(color, PieceType.ROOK)

    def pseudo_legal_moves(self, board: "Board", pos: Position) -> list[Position]:
        return self._ray_moves(board, pos, ((1, 0), (-1, 0), (0, 1), (0, -1)))


class Bishop(Piece):
    def __init__(self, color: Color):
        super().__init__(color, PieceType.BISHOP)

    def pseudo_legal_moves(self, board: "Board", pos: Position) -> list[Position]:
        return self._ray_moves(board, pos, ((1, 1), (1, -1), (-1, 1), (-1, -1)))


class Knight(Piece):
    def __init__(self, color: Color):
        super().__init__(color, PieceType.KNIGHT)

    def pseudo_legal_moves(self, board: "Board", pos: Position) -> list[Position]:
        moves: list[Position] = []
        for dr, dc in ((2, 1), (2, -1), (-2, 1), (-2, -1), (1, 2), (1, -2), (-1, 2), (-1, -2)):
            r, c = pos.row + dr, pos.col + dc
            if 0 <= r < 8 and 0 <= c < 8:
                target = Position(r, c)
                occ = board.get_piece(target)
                if occ is None or occ.color != self.color:
                    moves.append(target)
        return moves


class Pawn(Piece):
    def __init__(self, color: Color):
        super().__init__(color, PieceType.PAWN)

    def pseudo_legal_moves(self, board: "Board", pos: Position) -> list[Position]:
        moves: list[Position] = []
        direction = 1 if self.color == Color.WHITE else -1
        start_row = 1 if self.color == Color.WHITE else 6

        one_step_r = pos.row + direction
        if 0 <= one_step_r < 8:
            one_step = Position(one_step_r, pos.col)
            if board.get_piece(one_step) is None:
                moves.append(one_step)
                two_step_r = pos.row + 2 * direction
                if pos.row == start_row and 0 <= two_step_r < 8:
                    two_step = Position(two_step_r, pos.col)
                    if board.get_piece(two_step) is None:
                        moves.append(two_step)

            for dc in (-1, 1):
                cap_c = pos.col + dc
                if 0 <= cap_c < 8:
                    cap_pos = Position(one_step_r, cap_c)
                    occ = board.get_piece(cap_pos)
                    if occ is not None and occ.color != self.color:
                        moves.append(cap_pos)
        return moves


def create_piece(color: Color, piece_type: PieceType) -> Piece:
    mapping: dict[PieceType, type[Piece]] = {
        PieceType.KING: King,
        PieceType.QUEEN: Queen,
        PieceType.ROOK: Rook,
        PieceType.BISHOP: Bishop,
        PieceType.KNIGHT: Knight,
        PieceType.PAWN: Pawn,
    }
    return mapping[piece_type](color)
