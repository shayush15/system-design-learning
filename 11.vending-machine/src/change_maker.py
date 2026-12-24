from decimal import Decimal
from typing import Dict, List, Optional

from enums import Denomination, InsufficientChangeError


class CashBox:
    """Bounded coin/note cash box supporting dry-run exact change & atomic commit."""

    def __init__(self, initial_float: Optional[Dict[Denomination, int]] = None) -> None:
        self._counts: Dict[Denomination, int] = {d: 0 for d in Denomination}
        if initial_float:
            for denom, qty in initial_float.items():
                if qty < 0:
                    raise ValueError("Denomination count cannot be negative.")
                self._counts[denom] = qty

    def plan_change(
        self,
        change_amount: Decimal,
        pending_inserted: Dict[Denomination, int],
    ) -> Dict[Denomination, int]:
        """Compute exact change using available float + currently inserted coins/notes."""
        if change_amount == Decimal("0"):
            return {}
        if change_amount < Decimal("0"):
            raise ValueError("Change amount cannot be negative.")

        available: Dict[Denomination, int] = {
            d: self._counts[d] + pending_inserted.get(d, 0) for d in Denomination
        }
        denoms_desc: List[Denomination] = sorted(
            Denomination, key=lambda d: d.value, reverse=True
        )
        target = int(change_amount)
        result: Dict[Denomination, int] = {}

        if not self._backtrack(denoms_desc, 0, target, available, result):
            raise InsufficientChangeError(
                f"Cannot make exact change for {change_amount}."
            )
        return result

    def _backtrack(
        self,
        denoms: List[Denomination],
        idx: int,
        remaining: int,
        available: Dict[Denomination, int],
        chosen: Dict[Denomination, int],
    ) -> bool:
        if remaining == 0:
            return True
        if idx >= len(denoms):
            return False

        denom = denoms[idx]
        val = int(denom.value)
        max_take = min(remaining // val, available.get(denom, 0))

        for take in range(max_take, -1, -1):
            if take > 0:
                chosen[denom] = take
            elif denom in chosen:
                del chosen[denom]

            if self._backtrack(denoms, idx + 1, remaining - take * val, available, chosen):
                return True

        chosen.pop(denom, None)
        return False

    def commit_transaction(
        self,
        inserted: Dict[Denomination, int],
        change_out: Dict[Denomination, int],
    ) -> None:
        """Atomically absorb inserted coins/notes and dispense change."""
        for denom, qty in inserted.items():
            self._counts[denom] = self._counts.get(denom, 0) + qty
        for denom, qty in change_out.items():
            if self._counts[denom] < qty:
                raise InsufficientChangeError(
                    f"CashBox invariant violated for {denom.value}."
                )
            self._counts[denom] -= qty

    def total_cash(self) -> Decimal:
        return sum(
            (d.value * qty for d, qty in self._counts.items()),
            Decimal("0"),
        )

    def inventory(self) -> Dict[Denomination, int]:
        return dict(self._counts)
