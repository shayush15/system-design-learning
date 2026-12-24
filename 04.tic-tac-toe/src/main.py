from enums import GameStatus, Symbol
from models import Player, Position
from service import GameService
from strategies import MinimaxAIStrategy, RandomAIStrategy


def main() -> None:
    svc = GameService()

    # 1. 3x3 Minimax AI vs Minimax AI (should always end in DRAW)
    p_x = Player(player_id="ai_x", name="Minimax-X", symbol=Symbol.X)
    p_o = Player(player_id="ai_o", name="Minimax-O", symbol=Symbol.O)
    game = svc.create_game(p_x, p_o, board_size=3, game_id="demo_3x3")

    ai_x = MinimaxAIStrategy(max_depth=9)
    ai_o = MinimaxAIStrategy(max_depth=9)

    print("=== 3x3 Minimax vs Minimax ===")
    while game.status is GameStatus.IN_PROGRESS:
        if game.current_turn is Symbol.X:
            move = game.make_strategy_move(p_x.player_id, ai_x)
        else:
            move = game.make_strategy_move(p_o.player_id, ai_o)
        print(f"Move #{move.seq}: {move.symbol.value} -> ({move.position.row}, {move.position.col})")

    print(f"Final Status: {game.status.value}")
    print(game.render_board())

    # 2. Undo & Replay demonstration
    print("\n=== Undo Last Move & Replay ===")
    undone = game.undo()
    print(f"Undid move #{undone.seq}, status is now: {game.status.value}")
    re_move = game.make_move(undone.player_id, undone.position)
    print(f"Re-applied move #{re_move.seq}, status is now: {game.status.value}")

    frames = game.replay()
    print(f"Replay has {len(frames)} frames. Last frame:")
    print(frames[-1].board_view)

    # 3. 4x4 Random AI match
    print("\n=== 4x4 Random AI Match ===")
    g4 = svc.create_game(
        Player("r_x", "Rand-X", Symbol.X),
        Player("r_o", "Rand-O", Symbol.O),
        board_size=4,
        game_id="demo_4x4",
    )
    rng_x = RandomAIStrategy(seed=42)
    rng_o = RandomAIStrategy(seed=99)
    while g4.status is GameStatus.IN_PROGRESS:
        if g4.current_turn is Symbol.X:
            g4.make_strategy_move("r_x", rng_x)
        else:
            g4.make_strategy_move("r_o", rng_o)
    print(f"4x4 Result: {g4.status.value}, Winner: {g4.winner.name if g4.winner else 'None'}")
    print(g4.render_board())


if __name__ == "__main__":
    main()
