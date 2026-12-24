import threading
from collections import deque
from datetime import datetime, timezone
from typing import Optional, Sequence
from uuid import uuid4

from enums import GameStatus, OvershootRule
from models import Board, InvalidTurnError, Player, TurnEvent
from strategies import DiceStrategy, StandardDiceStrategy


class SnakeAndLadderGame:
    """Thread-safe multi-player Snake and Ladder match orchestrator."""

    def __init__(
        self,
        game_id: str,
        board: Board,
        players: Sequence[Player],
        dice_strategy: DiceStrategy,
        overshoot_rule: OvershootRule = OvershootRule.EXACT_ROLL,
    ) -> None:
        if len(players) < 2:
            raise ValueError("At least 2 players are required.")
        player_ids = [p.player_id for p in players]
        if len(set(player_ids)) != len(player_ids):
            raise ValueError("All players must have unique IDs.")

        self._game_id = game_id
        self._board = board
        self._dice = dice_strategy
        self._overshoot_rule = overshoot_rule

        self._players_by_id: dict[str, Player] = {p.player_id: p for p in players}
        self._positions: dict[str, int] = {p.player_id: 0 for p in players}
        self._turn_queue: deque[str] = deque(player_ids)
        self._status: GameStatus = GameStatus.IN_PROGRESS
        self._winner: Optional[Player] = None
        self._history: list[TurnEvent] = []
        self._turn_seq: int = 0
        self._lock = threading.RLock()

    @property
    def game_id(self) -> str:
        return self._game_id

    @property
    def status(self) -> GameStatus:
        with self._lock:
            return self._status

    @property
    def winner(self) -> Optional[Player]:
        with self._lock:
            return self._winner

    @property
    def current_player(self) -> Player:
        with self._lock:
            return self._players_by_id[self._turn_queue[0]]

    def get_position(self, player_id: str) -> int:
        with self._lock:
            if player_id not in self._positions:
                raise KeyError(f"Unknown player_id '{player_id}'.")
            return self._positions[player_id]

    def get_all_positions(self) -> dict[str, int]:
        with self._lock:
            return dict(self._positions)

    def get_history(self) -> list[TurnEvent]:
        with self._lock:
            return list(self._history)

    def roll_and_move(self, player_id: str) -> TurnEvent:
        """Execute a turn for `player_id` atomically."""
        with self._lock:
            if self._status is not GameStatus.IN_PROGRESS:
                raise InvalidTurnError("Game has already finished.")
            if player_id not in self._players_by_id:
                raise InvalidTurnError(f"Unknown player_id '{player_id}'.")
            expected_id = self._turn_queue[0]
            if player_id != expected_id:
                expected_name = self._players_by_id[expected_id].name
                raise InvalidTurnError(
                    f"Not {player_id}'s turn; waiting for {expected_name} ({expected_id})."
                )

            dice_roll = self._dice.roll()
            from_pos = self._positions[player_id]
            candidate = from_pos + dice_roll
            board_size = self._board.size

            if candidate > board_size:
                if self._overshoot_rule is OvershootRule.EXACT_ROLL:
                    landed_pos = from_pos
                    final_pos = from_pos
                    jumps_triggered = ()
                else:
                    # BOUNCE_BACK: rebound backward from board_size
                    overshoot = candidate - board_size
                    landed_pos = max(0, board_size - overshoot)
                    final_pos, jumps_triggered = self._board.resolve_position(landed_pos)
            else:
                landed_pos = candidate
                final_pos, jumps_triggered = self._board.resolve_position(landed_pos)

            self._positions[player_id] = final_pos
            self._turn_seq += 1

            event = TurnEvent(
                turn_seq=self._turn_seq,
                player_id=player_id,
                dice_roll=dice_roll,
                from_pos=from_pos,
                landed_pos=landed_pos,
                final_pos=final_pos,
                jumps_triggered=jumps_triggered,
                timestamp=datetime.now(timezone.utc),
            )
            self._history.append(event)

            if final_pos == board_size:
                self._status = GameStatus.FINISHED
                self._winner = self._players_by_id[player_id]
            else:
                self._turn_queue.rotate(-1)

            return event


class GameService:
    """Manages multiple concurrent Snake and Ladder games."""

    def __init__(self) -> None:
        self._games: dict[str, SnakeAndLadderGame] = {}
        self._registry_lock = threading.Lock()

    def create_game(
        self,
        players: Sequence[Player],
        board: Optional[Board] = None,
        dice_strategy: Optional[DiceStrategy] = None,
        overshoot_rule: OvershootRule = OvershootRule.EXACT_ROLL,
        game_id: Optional[str] = None,
    ) -> SnakeAndLadderGame:
        gid = game_id or f"sal_{uuid4().hex[:8]}"
        resolved_board = board or Board(size=100)
        resolved_dice = dice_strategy or StandardDiceStrategy(num_dice=1, sides=6)
        with self._registry_lock:
            if gid in self._games:
                raise ValueError(f"Game '{gid}' already exists.")
            game = SnakeAndLadderGame(
                game_id=gid,
                board=resolved_board,
                players=players,
                dice_strategy=resolved_dice,
                overshoot_rule=overshoot_rule,
            )
            self._games[gid] = game
            return game

    def get_game(self, game_id: str) -> SnakeAndLadderGame:
        with self._registry_lock:
            game = self._games.get(game_id)
            if game is None:
                raise KeyError(f"Game '{game_id}' not found.")
            return game
