from decimal import Decimal
from typing import Dict, Optional

from enums import Denomination, DispenserJamError, InsufficientCashError


class NoteDispenserHandler:
    """Chain of Responsibility handler for a single note denomination."""

    def __init__(
        self,
        denomination: Denomination,
        count: int,
        next_handler: Optional["NoteDispenserHandler"] = None,
    ) -> None:
        if count < 0:
            raise ValueError("Initial note count cannot be negative.")
        self.denomination = denomination
        self.count = count
        self._next = next_handler

    def set_next(self, handler: "NoteDispenserHandler") -> "NoteDispenserHandler":
        self._next = handler
        return handler

    def plan(self, remaining: int, allocation: Dict[Denomination, int]) -> int:
        """Dry-run greedy allocation without mutating cassette inventory."""
        if remaining <= 0:
            return remaining
        denom_val = self.denomination.value
        needed = remaining // denom_val
        take = min(needed, self.count)
        if take > 0:
            allocation[self.denomination] = take
            remaining -= take * denom_val
        if remaining > 0 and self._next is not None:
            return self._next.plan(remaining, allocation)
        return remaining

    def commit(self, allocation: Dict[Denomination, int]) -> None:
        """Deduct planned notes from cassette inventory."""
        take = allocation.get(self.denomination, 0)
        if take > self.count:
            raise InsufficientCashError(
                f"Cassette {self.denomination.value} has {self.count}, needs {take}."
            )
        self.count -= take
        if self._next is not None:
            self._next.commit(allocation)

    def total_cash(self) -> int:
        subtotal = self.denomination.value * self.count
        if self._next is not None:
            subtotal += self._next.total_cash()
        return subtotal

    def inventory(self) -> Dict[Denomination, int]:
        result = {self.denomination: self.count}
        if self._next is not None:
            result.update(self._next.inventory())
        return result


class CashDispenser:
    """Facade around the 2000 -> 500 -> 100 Chain of Responsibility."""

    def __init__(
        self,
        count_2000: int = 10,
        count_500: int = 20,
        count_100: int = 50,
        simulate_jam: bool = False,
    ) -> None:
        self._h100 = NoteDispenserHandler(Denomination.ONE_HUNDRED, count_100)
        self._h500 = NoteDispenserHandler(Denomination.FIVE_HUNDRED, count_500, self._h100)
        self._h2000 = NoteDispenserHandler(Denomination.TWO_THOUSAND, count_2000, self._h500)
        self.simulate_jam = simulate_jam

    def plan_dispense(self, amount: Decimal) -> Dict[Denomination, int]:
        if amount <= Decimal("0") or amount % Decimal("100") != Decimal("0"):
            raise InsufficientCashError(
                f"Amount {amount} must be a positive multiple of 100."
            )
        allocation: Dict[Denomination, int] = {}
        remaining = self._h2000.plan(int(amount), allocation)
        if remaining != 0:
            raise InsufficientCashError(
                f"Cannot dispense {amount} with available cassettes {self.inventory()}."
            )
        return allocation

    def dispense(self, allocation: Dict[Denomination, int]) -> Dict[Denomination, int]:
        if self.simulate_jam:
            raise DispenserJamError("Mechanical jam detected in cash dispenser chute.")
        self._h2000.commit(allocation)
        return dict(allocation)

    def total_cash(self) -> Decimal:
        return Decimal(self._h2000.total_cash())

    def inventory(self) -> Dict[Denomination, int]:
        return self._h2000.inventory()
