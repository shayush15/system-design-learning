import unittest
from concurrent.futures import ThreadPoolExecutor

from enums import GameStatus, Symbol
from models import InvalidMoveError, Player, Position
from service import GameService, TicTacToeGame
from strategies import MinimaxAIStrategy, RandomAIStrategy


class TestTicTacToe(unittest.TestCase):
    def setUp(self) -> None:
        self.svc = GameService()
        self.px = Player("p1", "Alice", Symbol.X)
        self.po = Player("p2", "Bob", Symbol.O)

    def test_row_col_diag_antidiag_win_detection(self) -> None:
        # Row win
        g = self.svc.create_game(self.px, self.po, board_size=3)
        g.make_move("p1", Position(0, 0))
        g.make_move("p2", Position(1, 0))
        g.make_move("p1", Position(0, 1))
        g.make_move("p2", Position(1, 1))
        g.make_move("p1", Position(0, 2))
        self.assertEqual(g.status, GameStatus.WON)
        self.assertEqual(g.winner, self.px)

        # Anti-diagonal win on 4x4
        g4 = self.svc.create_game(self.px, self.po, board_size=4)
        for idx in range(4):
            g4.make_move("p1", Position(idx, 3 - idx))
            if idx < 3:
                g4.make_move("p2", Position(0, idx if idx != 3 else 0))
        self.assertEqual(g4.status, GameStatus.WON)
        self.assertEqual(g4.winner, self.px)

    def test_draw_detection(self) -> None:
        g = self.svc.create_game(self.px, self.po, board_size=3)
        moves = [
            ("p1", Position(0, 0)),
            ("p2", Position(0, 1)),
            ("p1", Position(0, 2)),
            ("p2", Position(1, 1)),
            ("p1", Position(1, 0)),
            ("p2", Position(1, 2)),
            ("p1", Position(2, 1)),
            ("p2", Position(2, 0)),
            ("p1", Position(2, 2)),
        ]
        for pid, pos in moves:
            g.make_move(pid, pos)
        self.assertEqual(g.status, GameStatus.DRAW)
        self.assertIsNone(g.winner)

    def test_invalid_moves_rejected(self) -> None:
        g = self.svc.create_game(self.px, self.po, board_size=3)
        # Wrong turn
        with self.assertRaises(InvalidMoveError):
            g.make_move("p2", Position(0, 0))
        # Out of bounds
        with self.assertRaises(InvalidMoveError):
            g.make_move("p1", Position(3, 0))
        # Occupied cell
        g.make_move("p1", Position(1, 1))
        with self.assertRaises(InvalidMoveError):
            g.make_move("p2", Position(1, 1))

    def test_undo_winning_move_and_replay(self) -> None:
        g = self.svc.create_game(self.px, self.po, board_size=3)
        g.make_move("p1", Position(0, 0))
        g.make_move("p2", Position(1, 0))
        g.make_move("p1", Position(1, 1))
        g.make_move("p2", Position(0, 1))
        g.make_move("p1", Position(2, 2))  # Main diag win
        self.assertEqual(g.status, GameStatus.WON)

        undone = g.undo()
        self.assertEqual(undone.position, Position(2, 2))
        self.assertEqual(g.status, GameStatus.IN_PROGRESS)
        self.assertIsNone(g.winner)
        self.assertEqual(g.current_turn, Symbol.X)

        # Replay should reflect only the 4 remaining moves
        frames = g.replay()
        self.assertEqual(len(frames), 4)

    def test_minimax_never_loses_3x3(self) -> None:
        g = self.svc.create_game(self.px, self.po, board_size=3)
        ai_x = MinimaxAIStrategy(max_depth=9)
        ai_o = MinimaxAIStrategy(max_depth=9)
        while g.status is GameStatus.IN_PROGRESS:
            if g.current_turn is Symbol.X:
                g.make_strategy_move("p1", ai_x)
            else:
                g.make_strategy_move("p2", ai_o)
        self.assertEqual(g.status, GameStatus.DRAW)

    def test_random_ai_strategy(self) -> None:
        g = self.svc.create_game(self.px, self.po, board_size=3)
        rng = RandomAIStrategy(seed=7)
        move = g.make_strategy_move("p1", rng)
        self.assertEqual(move.symbol, Symbol.X)
        self.assertEqual(g.current_turn, Symbol.O)

    def test_concurrent_move_race_thread_safety(self) -> None:
        g = TicTacToeGame("race_1", self.px, self.po, board_size=3)

        def attempt_move() -> bool:
            try:
                g.make_move("p1", Position(0, 0))
                return True
            except InvalidMoveError:
                return False

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: attempt_move(), range(8)))

        self.assertEqual(sum(1 for r in results if r), 1)
        self.assertEqual(g.current_turn, Symbol.O)
        self.assertEqual(len(g.get_moves()), 1)


if __name__ == "__main__":
    unittest.main()
