from typing import Optional
from enums import Color, PieceType
from models import MoveRecord, Position
from pieces import Bishop, King, Knight, Pawn, Piece, Queen, Rook, create_piece


class Board:
    def __init__(self, setup_standard: bool = True):
        self._grid: dict[Position, Piece] = {}
        if setup_standard:
            self._setup_standard_board()

    def _setup_standard_board(self) -> None:
        back_rank = [Rook, Knight, Bishop, Queen, King, Bishop, Knight, Rook]
        for col, cls in enumerate(back_rank):
            self._grid[Position(0, col)] = cls(Color.WHITE)
            self._grid[Position(1, col)] = Pawn(Color.WHITE)
            self._grid[Position(6, col)] = Pawn(Color.BLACK)
            self._grid[Position(7, col)] = cls(Color.BLACK)

    def get_piece(self, pos: Position) -> Optional[Piece]:
        return self._grid.get(pos)

    def set_piece(self, pos: Position, piece: Optional[Piece]) -> None:
        if piece is None:
            self._grid.pop(pos, None)
        else:
            self._grid[pos] = piece

    def find_king(self, color: Color) -> Optional[Position]:
        for pos, piece in self._grid.items():
            if piece.color == color and piece.piece_type == PieceType.KING:
                return pos
        return None

    def is_square_attacked(self, target: Position, by_color: Color) -> bool:
        for pos, piece in list(self._grid.items()):
            if piece.color != by_color:
                continue
            if piece.piece_type == PieceType.PAWN:
                direction = 1 if by_color == Color.WHITE else -1
                if target.row == pos.row + direction and abs(target.col - pos.col) == 1:
                    return True
            elif piece.piece_type == PieceType.KING:
                if abs(target.row - pos.row) <= 1 and abs(target.col - pos.col) <= 1 and target != pos:
                    return True
            else:
                if target in piece.pseudo_legal_moves(self, pos):
                    return True
        return False

    def is_in_check(self, color: Color) -> bool:
        king_pos = self.find_king(color)
        if king_pos is None:
            return False
        return self.is_square_attacked(king_pos, color.opponent)

    def legal_moves(self, pos: Position) -> list[Position]:
        piece = self.get_piece(pos)
        if piece is None:
            return []
        legal: list[Position] = []
        for target in piece.pseudo_legal_moves(self, pos):
            # Castling cannot start in check or pass through an attacked square.
            if piece.piece_type == PieceType.KING and abs(target.col - pos.col) == 2:
                if self.is_in_check(piece.color):
                    continue
                mid_col = (pos.col + target.col) // 2
                if self.is_square_attacked(Position(pos.row, mid_col), piece.color.opponent):
                    continue
            record = self.apply_move(pos, target)
            leaves_in_check = self.is_in_check(piece.color)
            self.revert_move(record)
            if not leaves_in_check:
                legal.append(target)
        return legal

    def has_any_legal_move(self, color: Color) -> bool:
        for pos, piece in list(self._grid.items()):
            if piece.color == color and self.legal_moves(pos):
                return True
        return False

    def apply_move(
        self,
        from_pos: Position,
        to_pos: Position,
        promotion: PieceType = PieceType.QUEEN,
    ) -> MoveRecord:
        piece = self._grid.pop(from_pos, None)
        if piece is None:
            raise ValueError(f"No piece at {from_pos.to_algebraic()}")

        captured = self._grid.pop(to_pos, None)
        record = MoveRecord(
            from_pos=from_pos,
            to_pos=to_pos,
            moved_piece=piece,
            captured_piece=captured,
            prev_has_moved=piece.has_moved,
        )

        # Handle castling rook shift
        if piece.piece_type == PieceType.KING and abs(to_pos.col - from_pos.col) == 2:
            rook_from_col = 7 if to_pos.col == 6 else 0
            rook_to_col = 5 if to_pos.col == 6 else 3
            rook_from = Position(from_pos.row, rook_from_col)
            rook_to = Position(from_pos.row, rook_to_col)
            rook = self._grid.pop(rook_from)
            record.castling_rook_from = rook_from
            record.castling_rook_to = rook_to
            record.castling_rook_prev_moved = rook.has_moved
            rook.has_moved = True
            self._grid[rook_to] = rook

        # Handle pawn promotion
        if piece.piece_type == PieceType.PAWN and to_pos.row in (0, 7):
            if promotion in (PieceType.KING, PieceType.PAWN):
                raise ValueError("Cannot promote pawn to KING or PAWN")
            promoted = create_piece(piece.color, promotion)
            promoted.has_moved = True
            record.promoted_from = piece
            record.moved_piece = promoted
            self._grid[to_pos] = promoted
        else:
            piece.has_moved = True
            self._grid[to_pos] = piece

        return record

    def revert_move(self, record: MoveRecord) -> None:
        self._grid.pop(record.to_pos, None)
        restored = record.promoted_from or record.moved_piece
        restored.has_moved = record.prev_has_moved
        self._grid[record.from_pos] = restored
        if record.captured_piece is not None:
            self._grid[record.to_pos] = record.captured_piece

        if record.castling_rook_from and record.castling_rook_to:
            rook = self._grid.pop(record.castling_rook_to)
            rook.has_moved = record.castling_rook_prev_moved
            self._grid[record.castling_rook_from] = rook
