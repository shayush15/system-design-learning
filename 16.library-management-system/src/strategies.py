from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal, ROUND_HALF_UP

PENNY = Decimal("0.01")


class FineCalculationStrategy(ABC):
    """Computes overdue fines in exact Decimal currency."""

    @abstractmethod
    def calculate_fine(self, overdue_days: int) -> Decimal:
        """Return fine amount quantized to 0.01."""


class FlatDailyFineStrategy(FineCalculationStrategy):
    def __init__(self, daily_rate: Decimal = Decimal("0.50")) -> None:
        if daily_rate < Decimal("0.00"):
            raise ValueError("daily_rate must be non-negative")
        self._daily_rate = daily_rate

    def calculate_fine(self, overdue_days: int) -> Decimal:
        if overdue_days <= 0:
            return Decimal("0.00")
        return (self._daily_rate * Decimal(overdue_days)).quantize(PENNY, rounding=ROUND_HALF_UP)


class TieredProgressiveFineStrategy(FineCalculationStrategy):
    """Days 1-7: low_rate/day; Days 8+: high_rate/day."""

    def __init__(
        self,
        initial_rate: Decimal = Decimal("0.50"),
        escalated_rate: Decimal = Decimal("1.25"),
        tier_cutoff_days: int = 7,
    ) -> None:
        self._initial_rate = initial_rate
        self._escalated_rate = escalated_rate
        self._cutoff = tier_cutoff_days

    def calculate_fine(self, overdue_days: int) -> Decimal:
        if overdue_days <= 0:
            return Decimal("0.00")
        tier1_days = min(overdue_days, self._cutoff)
        tier2_days = max(0, overdue_days - self._cutoff)
        total = (
            self._initial_rate * Decimal(tier1_days)
            + self._escalated_rate * Decimal(tier2_days)
        )
        return total.quantize(PENNY, rounding=ROUND_HALF_UP)


class CappedFineDecorator(FineCalculationStrategy):
    """Caps any underlying fine strategy at a maximum ceiling."""

    def __init__(self, inner: FineCalculationStrategy, max_cap: Decimal) -> None:
        if max_cap < Decimal("0.00"):
            raise ValueError("max_cap must be non-negative")
        self._inner = inner
        self._max_cap = max_cap.quantize(PENNY, rounding=ROUND_HALF_UP)

    def calculate_fine(self, overdue_days: int) -> Decimal:
        raw = self._inner.calculate_fine(overdue_days)
        return min(raw, self._max_cap).quantize(PENNY, rounding=ROUND_HALF_UP)
