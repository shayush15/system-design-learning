from enums import GameStatus, JumpType, OvershootRule
from models import Board, Jump, Player
from service import GameService
from strategies import StandardDiceStrategy


def build_classic_board() -> Board:
    jumps = [
        Jump(4, 25, JumpType.LADDER),
        Jump(13, 46, JumpType.LADDER),
        Jump(33, 49, JumpType.LADDER),
        Jump(42, 63, JumpType.LADDER),
        Jump(50, 69, JumpType.LADDER),
        Jump(62, 81, JumpType.LADDER),
        Jump(74, 92, JumpType.LADDER),
        Jump(27, 5, JumpType.SNAKE),
        Jump(40, 3, JumpType.SNAKE),
        Jump(43, 18, JumpType.SNAKE),
        Jump(54, 31, JumpType.SNAKE),
        Jump(66, 45, JumpType.SNAKE),
        Jump(76, 58, JumpType.SNAKE),
        Jump(89, 53, JumpType.SNAKE),
        Jump(99, 41, JumpType.SNAKE),
    ]
    return Board(size=100, jumps=jumps)


def main() -> None:
    svc = GameService()
    board = build_classic_board()
    players = [
        Player("p1", "Alice"),
        Player("p2", "Bob"),
        Player("p3", "Charlie"),
    ]
    game = svc.create_game(
        players=players,
        board=board,
        dice_strategy=StandardDiceStrategy(num_dice=1, sides=6, seed=42),
        overshoot_rule=OvershootRule.BOUNCE_BACK,
        game_id="classic_100",
    )

    print("=== Snake & Ladder (100 squares, BOUNCE_BACK) ===")
    while game.status is GameStatus.IN_PROGRESS:
        curr = game.current_player
        ev = game.roll_and_move(curr.player_id)
        if ev.jumps_triggered or ev.final_pos == 100 or ev.turn_seq <= 10:
            jump_desc = (
                f" via {[f'{j.jump_type.value}({j.start}->{j.end})' for j in ev.jumps_triggered]}"
                if ev.jumps_triggered
                else ""
            )
            print(
                f"Turn #{ev.turn_seq:02d} | {curr.name:7s} rolled {ev.dice_roll}: "
                f"{ev.from_pos} -> {ev.landed_pos} -> {ev.final_pos}{jump_desc}"
            )

    print(f"\nWinner: {game.winner.name if game.winner else 'None'} in {len(game.get_history())} turns!")
    print("Final positions:", game.get_all_positions())


if __name__ == "__main__":
    main()
