import threading
from typing import Optional
from board import Board
from enums import Color, GameStatus, PieceType
from models import MoveRecord, Player, Position


class ChessGame:
    """Thread-safe Chess game orchestrator with Command-style undo & status tracking."""

    def __init__(self, white: Player, black: Player, board: Optional[Board] = None):
        if white.color != Color.WHITE or black.color != Color.BLACK:
            raise ValueError("Players must have matching WHITE and BLACK colors")
        self.white = white
        self.black = black
        self.board = board or Board()
        self.turn: Color = Color.WHITE
        self.status: GameStatus = GameStatus.ACTIVE
        self.winner: Optional[Player] = None
        self._history: list[MoveRecord] = []
        self._lock = threading.Lock()

    def _refresh_status_locked(self) -> None:
        in_check = self.board.is_in_check(self.turn)
        has_moves = self.board.has_any_legal_move(self.turn)
        if not has_moves:
            if in_check:
                self.status = GameStatus.CHECKMATE
                self.winner = self.white if self.turn == Color.BLACK else self.black
            else:
                self.status = GameStatus.STALEMATE
                self.winner = None
        elif in_check:
            self.status = GameStatus.CHECK
            self.winner = None
        else:
            self.status = GameStatus.ACTIVE
            self.winner = None

    def legal_moves_from(self, square: str) -> list[str]:
        pos = Position.from_algebraic(square)
        with self._lock:
            piece = self.board.get_piece(pos)
            if piece is None or piece.color != self.turn:
                return []
            return [p.to_algebraic() for p in self.board.legal_moves(pos)]

    def make_move(
        self,
        from_square: str,
        to_square: str,
        promotion: PieceType = PieceType.QUEEN,
    ) -> MoveRecord:
        from_pos = Position.from_algebraic(from_square)
        to_pos = Position.from_algebraic(to_square)

        with self._lock:
            if self.status in (GameStatus.CHECKMATE, GameStatus.STALEMATE, GameStatus.RESIGNED):
                raise ValueError(f"Game is already over ({self.status.value})")
            piece = self.board.get_piece(from_pos)
            if piece is None:
                raise ValueError(f"No piece at {from_square}")
            if piece.color != self.turn:
                raise ValueError(f"It is {self.turn.value}'s turn")
            if to_pos not in self.board.legal_moves(from_pos):
                raise ValueError(f"Illegal move: {from_square} -> {to_square}")

            record = self.board.apply_move(from_pos, to_pos, promotion=promotion)
            self._history.append(record)
            self.turn = self.turn.opponent
            self._refresh_status_locked()
            return record

    def undo_last_move(self) -> MoveRecord:
        with self._lock:
            if not self._history:
                raise ValueError("No moves to undo")
            record = self._history.pop()
            self.board.revert_move(record)
            self.turn = self.turn.opponent
            self._refresh_status_locked()
            return record

    def resign(self, color: Color) -> None:
        with self._lock:
            if self.status in (GameStatus.CHECKMATE, GameStatus.STALEMATE, GameStatus.RESIGNED):
                raise ValueError("Game already finished")
            self.status = GameStatus.RESIGNED
            self.winner = self.black if color == Color.WHITE else self.white
