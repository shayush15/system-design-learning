import os
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

sys.path.insert(0, os.path.dirname(__file__))

from beverages import (
    Cappuccino,
    CaramelSyrupDecorator,
    Espresso,
    ExtraEspressoShotDecorator,
    Latte,
    MilkDecorator,
    SugarDecorator,
)
from coffee_machine import CoffeeVendingMachine
from enums import (
    CoffeeStateType,
    IngredientType,
    InsufficientIngredientError,
    InsufficientPaymentError,
    InvalidStateError,
)
from inventory import IngredientInventory, RecordingAlertObserver


class TestCoffeeVendingMachine(unittest.TestCase):
    def setUp(self) -> None:
        self.alert_obs = RecordingAlertObserver()
        self.inv = IngredientInventory(
            initial_stock={
                IngredientType.COFFEE_BEANS: 100,
                IngredientType.WATER: 500,
                IngredientType.MILK: 500,
                IngredientType.SUGAR: 50,
                IngredientType.CARAMEL_SYRUP: 60,
                IngredientType.CUP: 4,
            },
            low_thresholds={
                IngredientType.COFFEE_BEANS: 40,
                IngredientType.CUP: 1,
            },
            observers=[self.alert_obs],
        )
        self.machine = CoffeeVendingMachine(self.inv)

    def test_decorator_cost_and_recipe_composition(self) -> None:
        drink = SugarDecorator(
            MilkDecorator(ExtraEspressoShotDecorator(Espresso()))
        )
        self.assertEqual(drink.cost(), Decimal("165.00"))
        self.assertEqual(
            drink.recipe(),
            {
                IngredientType.COFFEE_BEANS: 36,
                IngredientType.WATER: 100,
                IngredientType.MILK: 60,
                IngredientType.SUGAR: 8,
                IngredientType.CUP: 1,
            },
        )

    def test_full_brew_flow_and_change(self) -> None:
        drink = CaramelSyrupDecorator(Cappuccino())
        cost = self.machine.select_beverage(drink)
        self.assertEqual(cost, Decimal("175.00"))
        self.assertEqual(self.machine.state, CoffeeStateType.ORDER_SELECTED)

        self.machine.insert_payment(Decimal("100.00"))
        with self.assertRaises(InsufficientPaymentError):
            self.machine.brew()

        self.machine.insert_payment(Decimal("100.00"))
        self.assertEqual(self.machine.state, CoffeeStateType.PAID)

        receipt = self.machine.brew()
        self.assertEqual(receipt.change_returned, Decimal("25.00"))
        self.assertEqual(self.machine.state, CoffeeStateType.IDLE)
        self.assertEqual(self.inv.snapshot()[IngredientType.CUP], 3)

    def test_atomic_deduction_fails_without_partial_mutation(self) -> None:
        before = self.inv.snapshot()
        # Drain milk to 50ml so Latte (needs 180ml) fails
        self.inv.consume({IngredientType.MILK: 450})
        snap_before_fail = self.inv.snapshot()

        with self.assertRaises(InsufficientIngredientError):
            self.inv.consume(Latte().recipe())

        self.assertEqual(self.inv.snapshot(), snap_before_fail)
        self.assertEqual(before[IngredientType.COFFEE_BEANS], 100)

    def test_low_ingredient_alerts_and_out_of_cups_recovery(self) -> None:
        for _ in range(4):
            self.machine.select_beverage(Espresso())
            self.machine.insert_payment(Decimal("100.00"))
            self.machine.brew()

        self.assertEqual(self.machine.state, CoffeeStateType.OUT_OF_INGREDIENTS)
        alert_types = {a.ingredient for a in self.alert_obs.alerts}
        self.assertIn(IngredientType.CUP, alert_types)
        self.assertIn(IngredientType.COFFEE_BEANS, alert_types)

        with self.assertRaises(InvalidStateError):
            self.machine.select_beverage(Espresso())

        self.machine.refill(IngredientType.CUP, 5)
        self.assertEqual(self.machine.state, CoffeeStateType.IDLE)

    def test_cancel_refunds_payment(self) -> None:
        self.machine.select_beverage(Espresso())
        self.machine.insert_payment(Decimal("50.00"))
        refund = self.machine.cancel()
        self.assertEqual(refund, Decimal("50.00"))
        self.assertEqual(self.machine.state, CoffeeStateType.IDLE)

    def test_concurrent_inventory_consumption_never_negative(self) -> None:
        def try_consume(_: int) -> bool:
            try:
                self.inv.consume(Espresso().recipe())
                return True
            except InsufficientIngredientError:
                return False

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(try_consume, range(10)))

        # Only 4 cups initially available
        self.assertEqual(sum(results), 4)
        self.assertEqual(self.inv.snapshot()[IngredientType.CUP], 0)


if __name__ == "__main__":
    unittest.main()
