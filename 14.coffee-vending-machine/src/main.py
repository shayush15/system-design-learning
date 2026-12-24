from decimal import Decimal

from beverages import (
    CaramelSyrupDecorator,
    ExtraEspressoShotDecorator,
    Latte,
    MilkDecorator,
    SugarDecorator,
)
from coffee_machine import CoffeeVendingMachine
from enums import IngredientType, InsufficientIngredientError
from inventory import ConsoleAlertObserver, IngredientInventory


def main() -> None:
    inv = IngredientInventory(
        initial_stock={
            IngredientType.COFFEE_BEANS: 50,
            IngredientType.WATER: 250,
            IngredientType.MILK: 300,
            IngredientType.SUGAR: 30,
            IngredientType.CARAMEL_SYRUP: 50,
            IngredientType.CUP: 3,
        },
        observers=[ConsoleAlertObserver()],
    )
    machine = CoffeeVendingMachine(inv)

    # Decorate a Latte with Extra Espresso Shot + Caramel Syrup + Sugar
    drink = SugarDecorator(CaramelSyrupDecorator(ExtraEspressoShotDecorator(Latte())))
    price = machine.select_beverage(drink)
    print(f"[1] Selected: {drink.description()} | Price: {price} | State: {machine.state.value}")

    machine.insert_payment(Decimal("250.00"))
    print(f"[2] Paid 250.00 | State: {machine.state.value}")

    receipt = machine.brew()
    print(
        f"[3] Brewed: {receipt.description} | Change: {receipt.change_returned} | "
        f"State: {machine.state.value}"
    )

    # Next order requiring extra milk -> should fail atomically without deducting beans/water
    heavy_milk_latte = MilkDecorator(Latte())
    try:
        machine.select_beverage(heavy_milk_latte)
    except InsufficientIngredientError as exc:
        print(f"[4] Blocked order safely: {exc} | Stock intact: {inv.snapshot()[IngredientType.CUP]} cups")


if __name__ == "__main__":
    main()
