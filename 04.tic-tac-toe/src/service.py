import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from commands import PlaceMarkCommand
from enums import GameStatus, Symbol
from models import Board, InvalidMoveError, Move, Player, Position
from strategies import MoveStrategy


@dataclass(frozen=True)
class ReplayFrame:
    """Snapshot of a single step during match replay."""

    seq: int
    move: Move
    board_view: str


class TicTacToeGame:
    """Thread-safe NxN Tic-Tac-Toe match orchestrator."""

    def __init__(
        self,
        game_id: str,
        player_x: Player,
        player_o: Player,
        board_size: int = 3,
    ) -> None:
        if player_x.symbol is not Symbol.X or player_o.symbol is not Symbol.O:
            raise ValueError("player_x must have Symbol.X and player_o must have Symbol.O.")
        if player_x.player_id == player_o.player_id:
            raise ValueError("Players must have distinct IDs.")

        self._game_id = game_id
        self._board = Board(size=board_size)
        self._players: dict[Symbol, Player] = {
            Symbol.X: player_x,
            Symbol.O: player_o,
        }
        self._players_by_id: dict[str, Player] = {
            player_x.player_id: player_x,
            player_o.player_id: player_o,
        }
        self._current_turn: Symbol = Symbol.X
        self._status: GameStatus = GameStatus.IN_PROGRESS
        self._winner: Optional[Player] = None
        self._undo_stack: list[PlaceMarkCommand] = []
        self._seq_counter: int = 0
        self._lock = threading.RLock()

    @property
    def game_id(self) -> str:
        return self._game_id

    @property
    def status(self) -> GameStatus:
        with self._lock:
            return self._status

    @property
    def current_turn(self) -> Symbol:
        with self._lock:
            return self._current_turn

    @property
    def winner(self) -> Optional[Player]:
        with self._lock:
            return self._winner

    @property
    def board_size(self) -> int:
        return self._board.size

    def render_board(self) -> str:
        with self._lock:
            return self._board.render()

    def get_moves(self) -> list[Move]:
        with self._lock:
            return [cmd.move for cmd in self._undo_stack if cmd.move is not None]

    def make_move(self, player_id: str, pos: Position) -> Move:
        with self._lock:
            cmd = PlaceMarkCommand(self, player_id, pos)
            move = cmd.execute()
            self._undo_stack.append(cmd)
            return move

    def make_strategy_move(self, player_id: str, strategy: MoveStrategy) -> Move:
        """Compute and apply a move atomically using the provided strategy."""
        with self._lock:
            player = self._validate_turn(player_id)
            pos = strategy.choose_move(self._board, player.symbol)
            return self.make_move(player_id, pos)

    def undo(self) -> Move:
        """Undo the most recent move, restoring board, turn, and status."""
        with self._lock:
            if not self._undo_stack:
                raise InvalidMoveError("No moves to undo.")
            cmd = self._undo_stack.pop()
            undone_move = cmd.move
            cmd.undo()
            assert undone_move is not None
            return undone_move

    def replay(self) -> list[ReplayFrame]:
        """Reconstruct the full match progression from move history."""
        with self._lock:
            moves = self.get_moves()

        replay_board = Board(size=self._board.size)
        frames: list[ReplayFrame] = []
        for move in moves:
            replay_board.apply_move(move.position, move.symbol)
            frames.append(
                ReplayFrame(seq=move.seq, move=move, board_view=replay_board.render())
            )
        return frames

    def _validate_turn(self, player_id: str) -> Player:
        if self._status is not GameStatus.IN_PROGRESS:
            raise InvalidMoveError(f"Game is already {self._status.value}.")
        player = self._players_by_id.get(player_id)
        if player is None:
            raise InvalidMoveError(f"Unknown player_id '{player_id}'.")
        if player.symbol is not self._current_turn:
            raise InvalidMoveError(
                f"Not {player.name}'s turn; expected {self._current_turn.value}."
            )
        return player

    def _apply_move_internal(self, player_id: str, pos: Position) -> Move:
        player = self._validate_turn(player_id)
        won = self._board.apply_move(pos, player.symbol)
        self._seq_counter += 1
        move = Move(
            seq=self._seq_counter,
            player_id=player_id,
            symbol=player.symbol,
            position=pos,
            timestamp=datetime.now(timezone.utc),
        )
        if won:
            self._status = GameStatus.WON
            self._winner = player
        elif self._board.is_full():
            self._status = GameStatus.DRAW
        else:
            self._current_turn = self._current_turn.opponent
        return move

    def _revert_move_internal(self, move: Move) -> None:
        self._board.revert_move(move.position, move.symbol)
        self._status = GameStatus.IN_PROGRESS
        self._winner = None
        self._current_turn = move.symbol


class GameService:
    """Manages multiple concurrent Tic-Tac-Toe games."""

    def __init__(self) -> None:
        self._games: dict[str, TicTacToeGame] = {}
        self._registry_lock = threading.Lock()

    def create_game(
        self,
        player_x: Player,
        player_o: Player,
        board_size: int = 3,
        game_id: Optional[str] = None,
    ) -> TicTacToeGame:
        gid = game_id or f"ttt_{uuid4().hex[:8]}"
        with self._registry_lock:
            if gid in self._games:
                raise ValueError(f"Game '{gid}' already exists.")
            game = TicTacToeGame(
                game_id=gid,
                player_x=player_x,
                player_o=player_o,
                board_size=board_size,
            )
            self._games[gid] = game
            return game

    def get_game(self, game_id: str) -> TicTacToeGame:
        with self._registry_lock:
            game = self._games.get(game_id)
            if game is None:
                raise KeyError(f"Game '{game_id}' not found.")
            return game
