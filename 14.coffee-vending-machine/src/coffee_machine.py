import threading
from decimal import Decimal
from typing import Optional

from beverages import Beverage
from enums import CoffeeStateType, IngredientType
from inventory import IngredientInventory
from models import BrewReceipt
from states import CoffeeMachineState, IdleState, OutOfIngredientsState


class CoffeeVendingMachine:
    """Thread-safe Coffee Vending Machine orchestrator (State + Decorator + Observer)."""

    def __init__(self, inventory: IngredientInventory) -> None:
        self.inventory = inventory
        self._lock = threading.RLock()
        self.selected_beverage: Optional[Beverage] = None
        self.paid_amount: Decimal = Decimal("0.00")
        self._state: CoffeeMachineState = (
            IdleState()
            if inventory.snapshot().get(IngredientType.CUP, 0) > 0
            else OutOfIngredientsState()
        )

    @property
    def state(self) -> CoffeeStateType:
        with self._lock:
            return self._state.state_type

    def transition_to(self, new_state: CoffeeMachineState) -> None:
        self._state = new_state

    def select_beverage(self, beverage: Beverage) -> Decimal:
        with self._lock:
            return self._state.select_beverage(self, beverage)

    def insert_payment(self, amount: Decimal) -> Decimal:
        with self._lock:
            return self._state.insert_payment(self, amount)

    def brew(self) -> BrewReceipt:
        with self._lock:
            return self._state.brew(self)

    def cancel(self) -> Decimal:
        with self._lock:
            return self._state.cancel(self)

    def refill(self, ingredient: IngredientType, qty: int) -> None:
        with self._lock:
            self._state.refill(self, ingredient, qty)
