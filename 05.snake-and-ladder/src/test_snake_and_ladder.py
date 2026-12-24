import unittest
from concurrent.futures import ThreadPoolExecutor

from enums import GameStatus, JumpType, OvershootRule
from models import Board, InvalidBoardError, InvalidTurnError, Jump, Player
from service import GameService, SnakeAndLadderGame
from strategies import SequenceDiceStrategy, StandardDiceStrategy


class TestSnakeAndLadder(unittest.TestCase):
    def setUp(self) -> None:
        self.svc = GameService()
        self.p1 = Player("p1", "Alice")
        self.p2 = Player("p2", "Bob")

    def test_board_rejects_invalid_jumps_and_cycles(self) -> None:
        # Invalid snake direction
        with self.assertRaises(InvalidBoardError):
            Jump(10, 20, JumpType.SNAKE)

        # Invalid ladder direction
        with self.assertRaises(InvalidBoardError):
            Jump(20, 10, JumpType.LADDER)

        # Duplicate start square
        with self.assertRaises(InvalidBoardError):
            Board(
                size=50,
                jumps=[
                    Jump(10, 25, JumpType.LADDER),
                    Jump(10, 5, JumpType.SNAKE),
                ],
            )

        # Direct 2-node cycle: 10 -> 30 -> 10
        with self.assertRaises(InvalidBoardError):
            Board(
                size=50,
                jumps=[
                    Jump(10, 30, JumpType.LADDER),
                    Jump(30, 10, JumpType.SNAKE),
                ],
            )

        # 3-node cycle: 10 -> 20 -> 40 -> 10
        with self.assertRaises(InvalidBoardError):
            Board(
                size=50,
                jumps=[
                    Jump(10, 20, JumpType.LADDER),
                    Jump(20, 40, JumpType.LADDER),
                    Jump(40, 10, JumpType.SNAKE),
                ],
            )

    def test_chained_jumps_resolve_correctly(self) -> None:
        board = Board(
            size=50,
            jumps=[
                Jump(5, 20, JumpType.LADDER),
                Jump(20, 12, JumpType.SNAKE),
            ],
        )
        dice = SequenceDiceStrategy([5])
        game = self.svc.create_game([self.p1, self.p2], board=board, dice_strategy=dice)
        ev = game.roll_and_move("p1")
        self.assertEqual(ev.landed_pos, 5)
        self.assertEqual(ev.final_pos, 12)
        self.assertEqual(len(ev.jumps_triggered), 2)

    def test_exact_roll_overshoot_stays_in_place(self) -> None:
        board = Board(size=10)
        dice = SequenceDiceStrategy([6, 1, 6, 1, 4])
        game = self.svc.create_game(
            [self.p1, self.p2],
            board=board,
            dice_strategy=dice,
            overshoot_rule=OvershootRule.EXACT_ROLL,
        )
        game.roll_and_move("p1")  # p1 -> 6
        game.roll_and_move("p2")  # p2 -> 1
        ev = game.roll_and_move("p1")  # p1 rolls 6 (6+6=12 > 10) -> stays at 6
        self.assertEqual(ev.final_pos, 6)
        self.assertEqual(game.status, GameStatus.IN_PROGRESS)

        game.roll_and_move("p2")  # p2 -> 2
        win_ev = game.roll_and_move("p1")  # p1 rolls 4 (6+4=10) -> wins!
        self.assertEqual(win_ev.final_pos, 10)
        self.assertEqual(game.status, GameStatus.FINISHED)
        self.assertEqual(game.winner, self.p1)

    def test_bounce_back_overshoot_and_snake(self) -> None:
        board = Board(size=10, jumps=[Jump(8, 3, JumpType.SNAKE)])
        # p1 rolls 6 -> 6; p2 rolls 1 -> 1; p1 rolls 6 -> 6+6=12 -> bounce to 8 -> snake to 3
        dice = SequenceDiceStrategy([6, 1, 6])
        game = self.svc.create_game(
            [self.p1, self.p2],
            board=board,
            dice_strategy=dice,
            overshoot_rule=OvershootRule.BOUNCE_BACK,
        )
        game.roll_and_move("p1")
        game.roll_and_move("p2")
        ev = game.roll_and_move("p1")
        self.assertEqual(ev.landed_pos, 8)
        self.assertEqual(ev.final_pos, 3)

    def test_out_of_turn_and_post_game_rejected(self) -> None:
        board = Board(size=10)
        dice = SequenceDiceStrategy([10])
        game = self.svc.create_game([self.p1, self.p2], board=board, dice_strategy=dice)
        with self.assertRaises(InvalidTurnError):
            game.roll_and_move("p2")

        game.roll_and_move("p1")
        self.assertEqual(game.status, GameStatus.FINISHED)
        with self.assertRaises(InvalidTurnError):
            game.roll_and_move("p2")

    def test_concurrent_roll_race_thread_safety(self) -> None:
        board = Board(size=100)
        game = SnakeAndLadderGame(
            "race",
            board,
            [self.p1, self.p2],
            StandardDiceStrategy(seed=1),
        )

        def try_roll() -> bool:
            try:
                game.roll_and_move("p1")
                return True
            except InvalidTurnError:
                return False

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: try_roll(), range(8)))

        self.assertEqual(sum(1 for r in results if r), 1)
        self.assertEqual(game.current_player, self.p2)
        self.assertEqual(len(game.get_history()), 1)


if __name__ == "__main__":
    unittest.main()
