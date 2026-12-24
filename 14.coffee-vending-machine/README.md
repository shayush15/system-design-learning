# Design Coffee Vending Machine (`14.coffee-vending-machine`)

Senior-level System Design & Low-Level Design module for an **Automated Smart Coffee Kiosk** with customizable add-ons and cloud ingredient telemetry.

## Contents

- [hld.md](./hld.md) — High-Level Design: kiosk fleet estimation, local recipe/inventory execution + cloud telemetry, REST/MQTT contracts, Postgres schemas, and failure modes.
- [lld.md](./lld.md) — Low-Level Design: Decorator Pattern for beverage add-ons (`ExtraMilk`, `Sugar`, `ExtraEspressoShot`, `CaramelSyrup`), thread-safe atomic `IngredientInventory` with low-ingredient Observer alerts, and State Pattern (`Idle`, `OrderSelected`, `Paid`, `Brewing`, `OutOfIngredients`).
- `src/` — Dependency-free Python 3.10+ implementation:
  - `enums.py` — `CoffeeStateType`, `IngredientType`, `BeverageType`, domain exceptions
  - `models.py` — `LowIngredientAlert`, `BrewReceipt`
  - `beverages.py` — `Beverage` component + base drinks (`Espresso`, `Latte`, `Cappuccino`) + Decorators (`MilkDecorator`, `SugarDecorator`, `ExtraEspressoShotDecorator`, `CaramelSyrupDecorator`)
  - `inventory.py` — Thread-safe `IngredientInventory` with atomic multi-ingredient deduction & low-threshold alerts
  - `states.py` — `CoffeeMachineState` interface + `IdleState`, `OrderSelectedState`, `PaidState`, `BrewingState`, `OutOfIngredientsState`
  - `coffee_machine.py` — Thread-safe `CoffeeVendingMachine` orchestrator (`RLock`)
  - `main.py` — End-to-end simulation (decorated beverage order, payment + change, low-ingredient alert, atomic rollback when out of ingredient)
  - `test_coffee_machine.py` — `unittest` suite covering decorators, atomic inventory deduction, state transitions, low-ingredient alerts, and concurrent orders

## Run Locally

```bash
cd 14.coffee-vending-machine/src
python -B main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
