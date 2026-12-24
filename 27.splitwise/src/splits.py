from abc import ABC, abstractmethod
from decimal import Decimal, ROUND_DOWN


class SplitStrategy(ABC):
    @abstractmethod
    def compute(
        self,
        total: Decimal,
        participants: list[str],
        values: list[Decimal] | None = None,
    ) -> dict[str, Decimal]:
        pass


class EqualSplitStrategy(SplitStrategy):
    def compute(self, total: Decimal, participants: list[str], values=None) -> dict[str, Decimal]:
        if not participants:
            raise ValueError("participants required")
        total_cents = int((total.quantize(Decimal("0.01")) * 100).to_integral_value())
        base, rem = divmod(total_cents, len(participants))
        return {
            uid: Decimal(base + (1 if i < rem else 0)) / Decimal("100")
            for i, uid in enumerate(participants)
        }


class ExactSplitStrategy(SplitStrategy):
    def compute(self, total: Decimal, participants: list[str], values: list[Decimal] | None = None) -> dict[str, Decimal]:
        if not values or len(values) != len(participants):
            raise ValueError("Exact split requires one amount per participant")
        total_q = total.quantize(Decimal("0.01"))
        vals_q = [v.quantize(Decimal("0.01")) for v in values]
        if sum(vals_q) != total_q:
            raise ValueError(f"Exact splits {sum(vals_q)} do not equal total {total_q}")
        return dict(zip(participants, vals_q))


class PercentSplitStrategy(SplitStrategy):
    def compute(self, total: Decimal, participants: list[str], values: list[Decimal] | None = None) -> dict[str, Decimal]:
        if not values or len(values) != len(participants):
            raise ValueError("Percent split requires one percentage per participant")
        if sum(values) != Decimal("100"):
            raise ValueError("Percentages must sum to 100")
        total_q = total.quantize(Decimal("0.01"))
        shares = [((total_q * pct) / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_DOWN) for pct in values]
        diff = total_q - sum(shares)
        if diff != Decimal("0.00"):
            shares[0] += diff
        return dict(zip(participants, shares))
