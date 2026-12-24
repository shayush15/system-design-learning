import random
from abc import ABC, abstractmethod
from typing import Optional

from enums import Symbol
from models import Board, Position


class MoveStrategy(ABC):
    """Strategy interface for selecting the next move on a board."""

    @abstractmethod
    def choose_move(self, board: Board, symbol: Symbol) -> Position:
        """Return a valid empty Position for `symbol`."""


class RandomAIStrategy(MoveStrategy):
    """Selects a uniformly random available cell."""

    def __init__(self, seed: Optional[int] = None) -> None:
        self._rng = random.Random(seed)

    def choose_move(self, board: Board, symbol: Symbol) -> Position:
        candidates = board.empty_positions()
        if not candidates:
            raise ValueError("No empty positions available on the board.")
        return self._rng.choice(candidates)


class MinimaxAIStrategy(MoveStrategy):
    """
    Optimal AI using Minimax with Alpha-Beta pruning.
    For boards larger than 3x3, `max_depth` bounds search time.
    """

    def __init__(self, max_depth: int = 9) -> None:
        if max_depth < 1:
            raise ValueError("max_depth must be >= 1.")
        self._max_depth = max_depth

    def choose_move(self, board: Board, symbol: Symbol) -> Position:
        candidates = board.empty_positions()
        if not candidates:
            raise ValueError("No empty positions available on the board.")

        best_score = -10_000
        best_pos = candidates[0]
        alpha = -10_000
        beta = 10_000

        for pos in candidates:
            won = board.apply_move(pos, symbol)
            if won:
                board.revert_move(pos, symbol)
                return pos
            score = self._minimax(
                board=board,
                depth=1,
                is_maximizing=False,
                ai_symbol=symbol,
                current_symbol=symbol.opponent,
                alpha=alpha,
                beta=beta,
            )
            board.revert_move(pos, symbol)
            if score > best_score:
                best_score = score
                best_pos = pos
            alpha = max(alpha, best_score)

        return best_pos

    def _minimax(
        self,
        board: Board,
        depth: int,
        is_maximizing: bool,
        ai_symbol: Symbol,
        current_symbol: Symbol,
        alpha: int,
        beta: int,
    ) -> int:
        if board.is_full() or depth >= self._max_depth:
            return 0

        candidates = board.empty_positions()
        if is_maximizing:
            best = -10_000
            for pos in candidates:
                won = board.apply_move(pos, current_symbol)
                if won:
                    score = 100 - depth
                else:
                    score = self._minimax(
                        board, depth + 1, False, ai_symbol, current_symbol.opponent, alpha, beta
                    )
                board.revert_move(pos, current_symbol)
                best = max(best, score)
                alpha = max(alpha, best)
                if beta <= alpha:
                    break
            return best
        else:
            best = 10_000
            for pos in candidates:
                won = board.apply_move(pos, current_symbol)
                if won:
                    score = -100 + depth
                else:
                    score = self._minimax(
                        board, depth + 1, True, ai_symbol, current_symbol.opponent, alpha, beta
                    )
                board.revert_move(pos, current_symbol)
                best = min(best, score)
                beta = min(beta, best)
                if beta <= alpha:
                    break
            return best
