from abc import ABC, abstractmethod
from decimal import Decimal
from models import CartItem


class PriceCalculator(ABC):
    @abstractmethod
    def total(self, items: list[CartItem]) -> Decimal:
        pass


class BasePriceCalculator(PriceCalculator):
    def total(self, items: list[CartItem]) -> Decimal:
        return sum((i.subtotal for i in items), Decimal("0.00")).quantize(Decimal("0.01"))


class PercentDiscountDecorator(PriceCalculator):
    def __init__(self, wrapped: PriceCalculator, percent: Decimal):
        self._wrapped = wrapped
        self._percent = percent

    def total(self, items: list[CartItem]) -> Decimal:
        base = self._wrapped.total(items)
        return (base * (Decimal("1") - self._percent / Decimal("100"))).quantize(Decimal("0.01"))


class FlatCouponDecorator(PriceCalculator):
    def __init__(self, wrapped: PriceCalculator, amount: Decimal, min_spend: Decimal = Decimal("0.00")):
        self._wrapped = wrapped
        self._amount = amount
        self._min_spend = min_spend

    def total(self, items: list[CartItem]) -> Decimal:
        base = self._wrapped.total(items)
        if base >= self._min_spend:
            return max(Decimal("0.00"), base - self._amount).quantize(Decimal("0.01"))
        return base
