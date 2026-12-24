import random
from abc import ABC, abstractmethod
from collections import deque
from typing import Iterable, Optional


class DiceStrategy(ABC):
    """Strategy interface for dice rolling."""

    @abstractmethod
    def roll(self) -> int:
        """Return the total dice roll value."""


class StandardDiceStrategy(DiceStrategy):
    """Rolls `num_dice` fair dice with `sides` faces."""

    def __init__(
        self, num_dice: int = 1, sides: int = 6, seed: Optional[int] = None
    ) -> None:
        if num_dice < 1 or sides < 2:
            raise ValueError("num_dice must be >= 1 and sides >= 2.")
        self._num_dice = num_dice
        self._sides = sides
        self._rng = random.Random(seed)

    def roll(self) -> int:
        return sum(self._rng.randint(1, self._sides) for _ in range(self._num_dice))


class SequenceDiceStrategy(DiceStrategy):
    """Deterministic dice strategy for testing and replay verification."""

    def __init__(self, rolls: Iterable[int]) -> None:
        self._rolls = deque(rolls)
        if not self._rolls:
            raise ValueError("SequenceDiceStrategy requires at least one roll.")

    def roll(self) -> int:
        if not self._rolls:
            raise RuntimeError("No more predetermined rolls remaining.")
        return self._rolls.popleft()
