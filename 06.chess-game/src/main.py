from enums import Color
from game import ChessGame
from models import Player


def run_demo() -> None:
    print("=== Chess Game Simulation (Fool's Mate + Undo) ===")
    game = ChessGame(Player("Alice", Color.WHITE), Player("Bob", Color.BLACK))

    for src, dst in [("f2", "f3"), ("e7", "e5"), ("g2", "g4"), ("d8", "h4")]:
        game.make_move(src, dst)
        print(f"Played {src} -> {dst} | Status: {game.status.value}")

    print(f"Winner: {game.winner.name} ({game.winner.color.value})")
    game.undo_last_move()
    print(f"After undo -> Status: {game.status.value} | Turn: {game.turn.value}")


if __name__ == "__main__":
    run_demo()
