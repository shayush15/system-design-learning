import unittest
from concurrent.futures import ThreadPoolExecutor
from board import Board
from enums import Color, GameStatus, PieceType
from game import ChessGame
from models import Player, Position
from pieces import King, Pawn, Queen, Rook


class TestChessGame(unittest.TestCase):
    def test_fools_mate_and_undo(self):
        game = ChessGame(Player("Alice", Color.WHITE), Player("Bob", Color.BLACK))
        game.make_move("f2", "f3")
        game.make_move("e7", "e5")
        game.make_move("g2", "g4")
        game.make_move("d8", "h4")
        self.assertEqual(game.status, GameStatus.CHECKMATE)
        self.assertEqual(game.winner.color, Color.BLACK)

        game.undo_last_move()
        self.assertEqual(game.status, GameStatus.ACTIVE)
        self.assertEqual(game.turn, Color.BLACK)

    def test_pinned_piece_cannot_expose_king(self):
        board = Board(setup_standard=False)
        board.set_piece(Position.from_algebraic("e1"), King(Color.WHITE))
        board.set_piece(Position.from_algebraic("e2"), Rook(Color.WHITE))
        board.set_piece(Position.from_algebraic("e8"), Rook(Color.BLACK))
        board.set_piece(Position.from_algebraic("a8"), King(Color.BLACK))

        game = ChessGame(Player("W", Color.WHITE), Player("B", Color.BLACK), board=board)
        # White rook on e2 is pinned vertically; moving off e-file must be rejected
        with self.assertRaises(ValueError):
            game.make_move("e2", "d2")
        # Moving along e-file is legal
        game.make_move("e2", "e4")
        self.assertEqual(game.turn, Color.BLACK)

    def test_castling_and_pawn_promotion(self):
        board = Board(setup_standard=False)
        board.set_piece(Position.from_algebraic("e1"), King(Color.WHITE))
        board.set_piece(Position.from_algebraic("h1"), Rook(Color.WHITE))
        board.set_piece(Position.from_algebraic("a7"), Pawn(Color.WHITE))
        board.set_piece(Position.from_algebraic("e8"), King(Color.BLACK))

        game = ChessGame(Player("W", Color.WHITE), Player("B", Color.BLACK), board=board)
        game.make_move("e1", "g1")  # Kingside castle
        self.assertEqual(board.get_piece(Position.from_algebraic("f1")).piece_type, PieceType.ROOK)

        game.make_move("e8", "d8")
        game.make_move("a7", "a8", promotion=PieceType.QUEEN)
        self.assertEqual(board.get_piece(Position.from_algebraic("a8")).piece_type, PieceType.QUEEN)

    def test_stalemate_detection(self):
        board = Board(setup_standard=False)
        board.set_piece(Position.from_algebraic("h8"), King(Color.BLACK))
        board.set_piece(Position.from_algebraic("f7"), Queen(Color.WHITE))
        board.set_piece(Position.from_algebraic("g6"), King(Color.WHITE))

        game = ChessGame(Player("W", Color.WHITE), Player("B", Color.BLACK), board=board)
        # Moving Qf7-g7 would be checkmate; Qf7-f6 leaves Black King on h8 with no moves and not in check? Wait:
        # With White King g6, White Queen e7 -> g7 is mate; White Queen f7 -> f6? h8->g7 attacked by Kg6, g8 attacked by Qf6? No.
        # Move White King g6->g5? Wait: put Queen on e7 -> c7? Easier: move Queen f7->g6? No, Kg6 is there.
        # Put White Queen on d7, move d7->g7? No, let's do standard stalemate: Kh8, White Kg6, Qf7 -> move Kg6->f6?
        # Wait: Kh8, White Kf6, Qg6 -> stalemate when Qg6! Let's place White Kf6, Qd6 and play Qd6-g6.
        board2 = Board(setup_standard=False)
        board2.set_piece(Position.from_algebraic("h8"), King(Color.BLACK))
        board2.set_piece(Position.from_algebraic("f6"), King(Color.WHITE))
        board2.set_piece(Position.from_algebraic("d3"), Queen(Color.WHITE))
        game2 = ChessGame(Player("W", Color.WHITE), Player("B", Color.BLACK), board=board2)
        game2.make_move("d3", "g6")
        self.assertEqual(game2.status, GameStatus.STALEMATE)

    def test_concurrent_move_only_one_succeeds(self):
        game = ChessGame(Player("W", Color.WHITE), Player("B", Color.BLACK))

        def try_open(_):
            try:
                game.make_move("e2", "e4")
                return "OK"
            except ValueError:
                return "REJECTED"

        with ThreadPoolExecutor(max_workers=10) as pool:
            outcomes = list(pool.map(try_open, range(10)))
        self.assertEqual(outcomes.count("OK"), 1)
        self.assertEqual(outcomes.count("REJECTED"), 9)


if __name__ == "__main__":
    unittest.main()
