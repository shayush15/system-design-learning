from abc import ABC, abstractmethod
from decimal import Decimal, ROUND_HALF_UP
from models import Order


class BillingStrategy(ABC):
    @abstractmethod
    def calculate_total(self, order: Order, tip_percent: Decimal = Decimal("0")) -> Decimal:
        pass


class StandardBillingStrategy(BillingStrategy):
    def __init__(self, tax_rate: Decimal = Decimal("0.08")):
        self._tax_rate = tax_rate

    def calculate_total(self, order: Order, tip_percent: Decimal = Decimal("0")) -> Decimal:
        sub = order.subtotal
        tax = sub * self._tax_rate
        tip = sub * (tip_percent / Decimal("100"))
        return (sub + tax + tip).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class SplitEvenlyBillingStrategy(StandardBillingStrategy):
    def __init__(self, diners: int, tax_rate: Decimal = Decimal("0.08")):
        if diners <= 0:
            raise ValueError("diners must be > 0")
        super().__init__(tax_rate=tax_rate)
        self._diners = diners

    def calculate_per_person(self, order: Order, tip_percent: Decimal = Decimal("0")) -> list[Decimal]:
        total = self.calculate_total(order, tip_percent)
        total_cents = int((total * 100).to_integral_value())
        base_cents, rem = divmod(total_cents, self._diners)
        return [
            Decimal(base_cents + (1 if i < rem else 0)) / Decimal("100")
            for i in range(self._diners)
        ]
