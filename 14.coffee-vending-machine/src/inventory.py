import threading
from abc import ABC, abstractmethod
from typing import Dict, List, Optional

from enums import IngredientType, InsufficientIngredientError
from models import LowIngredientAlert


class IngredientAlertObserver(ABC):
    @abstractmethod
    def on_low_ingredient(self, alert: LowIngredientAlert) -> None:
        pass


class ConsoleAlertObserver(IngredientAlertObserver):
    def on_low_ingredient(self, alert: LowIngredientAlert) -> None:
        print(
            f"  [ALERT] Low {alert.ingredient.value}: "
            f"remaining={alert.remaining} <= threshold={alert.threshold}"
        )


class RecordingAlertObserver(IngredientAlertObserver):
    def __init__(self) -> None:
        self.alerts: List[LowIngredientAlert] = []

    def on_low_ingredient(self, alert: LowIngredientAlert) -> None:
        self.alerts.append(alert)


class IngredientInventory:
    """Thread-safe ingredient hopper store with atomic multi-ingredient deduction."""

    def __init__(
        self,
        initial_stock: Optional[Dict[IngredientType, int]] = None,
        low_thresholds: Optional[Dict[IngredientType, int]] = None,
        observers: Optional[List[IngredientAlertObserver]] = None,
    ) -> None:
        self._lock = threading.Lock()
        self._stock: Dict[IngredientType, int] = {ing: 0 for ing in IngredientType}
        if initial_stock:
            for ing, qty in initial_stock.items():
                if qty < 0:
                    raise ValueError(f"Stock for {ing.value} cannot be negative.")
                self._stock[ing] = qty

        self._thresholds: Dict[IngredientType, int] = {
            IngredientType.COFFEE_BEANS: 36,
            IngredientType.WATER: 150,
            IngredientType.MILK: 200,
            IngredientType.SUGAR: 20,
            IngredientType.CARAMEL_SYRUP: 40,
            IngredientType.CUP: 2,
        }
        if low_thresholds:
            self._thresholds.update(low_thresholds)

        self._observers: List[IngredientAlertObserver] = list(observers or [])

    def add_observer(self, observer: IngredientAlertObserver) -> None:
        with self._lock:
            self._observers.append(observer)

    def has_sufficient(self, recipe: Dict[IngredientType, int]) -> bool:
        with self._lock:
            return all(
                self._stock.get(ing, 0) >= qty for ing, qty in recipe.items()
            )

    def consume(self, recipe: Dict[IngredientType, int]) -> None:
        """Atomically validate and deduct all ingredients, emitting low-stock alerts."""
        alerts_to_emit: List[LowIngredientAlert] = []
        with self._lock:
            for ing, qty in recipe.items():
                available = self._stock.get(ing, 0)
                if available < qty:
                    raise InsufficientIngredientError(
                        f"Insufficient {ing.value}: need {qty}, have {available}."
                    )

            for ing, qty in recipe.items():
                self._stock[ing] -= qty
                threshold = self._thresholds.get(ing, 0)
                if self._stock[ing] <= threshold:
                    alerts_to_emit.append(
                        LowIngredientAlert(
                            ingredient=ing,
                            remaining=self._stock[ing],
                            threshold=threshold,
                        )
                    )
            observers = list(self._observers)

        for alert in alerts_to_emit:
            for obs in observers:
                obs.on_low_ingredient(alert)

    def refill(self, ingredient: IngredientType, quantity: int) -> None:
        if quantity <= 0:
            raise ValueError("Refill quantity must be positive.")
        with self._lock:
            self._stock[ingredient] = self._stock.get(ingredient, 0) + quantity

    def snapshot(self) -> Dict[IngredientType, int]:
        with self._lock:
            return dict(self._stock)
