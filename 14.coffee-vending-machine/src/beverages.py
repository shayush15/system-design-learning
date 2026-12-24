from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Dict

from enums import IngredientType


class Beverage(ABC):
    """Component interface for Decorator Pattern."""

    @abstractmethod
    def cost(self) -> Decimal:
        pass

    @abstractmethod
    def description(self) -> str:
        pass

    @abstractmethod
    def recipe(self) -> Dict[IngredientType, int]:
        pass


class Espresso(Beverage):
    def cost(self) -> Decimal:
        return Decimal("100.00")

    def description(self) -> str:
        return "Espresso"

    def recipe(self) -> Dict[IngredientType, int]:
        return {
            IngredientType.COFFEE_BEANS: 18,
            IngredientType.WATER: 60,
            IngredientType.CUP: 1,
        }


class Latte(Beverage):
    def cost(self) -> Decimal:
        return Decimal("140.00")

    def description(self) -> str:
        return "Latte"

    def recipe(self) -> Dict[IngredientType, int]:
        return {
            IngredientType.COFFEE_BEANS: 18,
            IngredientType.WATER: 50,
            IngredientType.MILK: 180,
            IngredientType.CUP: 1,
        }


class Cappuccino(Beverage):
    def cost(self) -> Decimal:
        return Decimal("150.00")

    def description(self) -> str:
        return "Cappuccino"

    def recipe(self) -> Dict[IngredientType, int]:
        return {
            IngredientType.COFFEE_BEANS: 18,
            IngredientType.WATER: 50,
            IngredientType.MILK: 150,
            IngredientType.CUP: 1,
        }


class BeverageDecorator(Beverage, ABC):
    """Base Decorator wrapping a Beverage and merging cost/description/recipe."""

    def __init__(self, wrapped: Beverage) -> None:
        self._wrapped = wrapped

    @staticmethod
    def _merge_recipes(
        base: Dict[IngredientType, int], extra: Dict[IngredientType, int]
    ) -> Dict[IngredientType, int]:
        merged = dict(base)
        for ing, qty in extra.items():
            merged[ing] = merged.get(ing, 0) + qty
        return merged


class MilkDecorator(BeverageDecorator):
    def cost(self) -> Decimal:
        return self._wrapped.cost() + Decimal("20.00")

    def description(self) -> str:
        return f"{self._wrapped.description()} + Extra Milk"

    def recipe(self) -> Dict[IngredientType, int]:
        return self._merge_recipes(
            self._wrapped.recipe(), {IngredientType.MILK: 60}
        )


class SugarDecorator(BeverageDecorator):
    def cost(self) -> Decimal:
        return self._wrapped.cost() + Decimal("5.00")

    def description(self) -> str:
        return f"{self._wrapped.description()} + Sugar"

    def recipe(self) -> Dict[IngredientType, int]:
        return self._merge_recipes(
            self._wrapped.recipe(), {IngredientType.SUGAR: 8}
        )


class ExtraEspressoShotDecorator(BeverageDecorator):
    def cost(self) -> Decimal:
        return self._wrapped.cost() + Decimal("40.00")

    def description(self) -> str:
        return f"{self._wrapped.description()} + Extra Espresso Shot"

    def recipe(self) -> Dict[IngredientType, int]:
        return self._merge_recipes(
            self._wrapped.recipe(),
            {IngredientType.COFFEE_BEANS: 18, IngredientType.WATER: 40},
        )


class CaramelSyrupDecorator(BeverageDecorator):
    def cost(self) -> Decimal:
        return self._wrapped.cost() + Decimal("25.00")

    def description(self) -> str:
        return f"{self._wrapped.description()} + Caramel Syrup"

    def recipe(self) -> Dict[IngredientType, int]:
        return self._merge_recipes(
            self._wrapped.recipe(), {IngredientType.CARAMEL_SYRUP: 20}
        )
