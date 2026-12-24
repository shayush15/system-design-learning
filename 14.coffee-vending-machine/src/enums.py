from enum import Enum


class CoffeeStateType(str, Enum):
    IDLE = "IDLE"
    ORDER_SELECTED = "ORDER_SELECTED"
    PAID = "PAID"
    BREWING = "BREWING"
    OUT_OF_INGREDIENTS = "OUT_OF_INGREDIENTS"


class IngredientType(str, Enum):
    COFFEE_BEANS = "COFFEE_BEANS"   # grams
    WATER = "WATER"                 # ml
    MILK = "MILK"                   # ml
    SUGAR = "SUGAR"                 # grams
    CARAMEL_SYRUP = "CARAMEL_SYRUP" # ml
    CUP = "CUP"                     # count


class CoffeeMachineError(Exception):
    """Base domain exception for coffee vending machine."""


class InvalidStateError(CoffeeMachineError):
    """Raised when an operation is invalid for the current machine state."""


class InsufficientIngredientError(CoffeeMachineError):
    """Raised when one or more ingredients are insufficient for the recipe."""


class InsufficientPaymentError(CoffeeMachineError):
    """Raised when inserted payment is less than the beverage cost."""
