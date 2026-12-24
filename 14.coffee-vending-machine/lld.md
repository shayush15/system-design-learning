# Low-Level Design: Coffee Vending Machine

## 1. 45-Minute LLD Interview Flow

1. **0–5 min:** Clarify base beverages, add-ons (milk, sugar, extra espresso shot, syrup), payment/change, and ingredient alerts.
2. **5–12 min:** Identify `Beverage` + `BeverageDecorator`, `IngredientInventory` + `IngredientObserver`, and `CoffeeMachineState` (`Idle`, `OrderSelected`, `Paid`, `Brewing`, `OutOfIngredients`).
3. **12–25 min:** Design Decorator composition for `cost()`, `description()`, and `recipe()`; design atomic `consume()` in `IngredientInventory`.
4. **25–38 min:** Implement `CoffeeVendingMachine` with `RLock` and state transitions.
5. **38–45 min:** Test stacked decorators, atomic rollback on missing ingredient, low-ingredient alert emission, and concurrent brew attempts.

---

## 2. Core Entities, Enums & Invariants

- **Enums:** `CoffeeStateType`, `IngredientType` (`COFFEE_BEANS`, `WATER`, `MILK`, `SUGAR`, `CARAMEL_SYRUP`, `CUP`), `BeverageType`.
- **Invariants:**
  - `IngredientInventory` quantities are always `>= 0`.
  - `consume(recipe)` is all-or-nothing: if any ingredient is short, zero ingredients are deducted.
  - `LowIngredientAlert` fires once when an ingredient crosses at or below `low_threshold`.

---

## 3. UML Class Diagram

```mermaid
classDiagram
    class Beverage {
        <<interface>>
        +cost() Decimal
        +description() str
        +recipe() Dict~IngredientType, int~
    }

    class Espresso
    class Latte
    class Cappuccino
    class BeverageDecorator {
        <<abstract>>
        #Beverage _wrapped
    }
    class MilkDecorator
    class SugarDecorator
    class ExtraEspressoShotDecorator
    class CaramelSyrupDecorator

    Beverage <|.. Espresso
    Beverage <|.. Latte
    Beverage <|.. Cappuccino
    Beverage <|.. BeverageDecorator
    BeverageDecorator o-- Beverage
    BeverageDecorator <|-- MilkDecorator
    BeverageDecorator <|-- SugarDecorator
    BeverageDecorator <|-- ExtraEspressoShotDecorator
    BeverageDecorator <|-- CaramelSyrupDecorator

    class CoffeeVendingMachine {
        -CoffeeMachineState _state
        -IngredientInventory _inventory
        -RLock _lock
        +select_beverage(beverage)
        +insert_payment(amount)
        +brew()
        +cancel()
    }
```

---

## 4. Design Patterns & Why

1. **Decorator Pattern (`BeverageDecorator`):**
   - *Why:* Allows arbitrary stacking of add-ons (e.g., double espresso shot + extra milk + sugar) at runtime while computing exact price (`Decimal`) and merged ingredient quantities (`Dict[IngredientType, int]`).
   - *Tradeoff:* Deeply stacked decorators add tiny call-stack overhead (3–5 wrappers max), which is negligible and far cleaner than a Cartesian product of subclasses.
2. **State Pattern (`CoffeeMachineState`):**
   - *Why:* Prevents brewing before payment, prevents selecting a new drink mid-brew, and handles `cancel()` refunds cleanly in `OrderSelected` / `Paid` states.
3. **Observer Pattern (`IngredientAlertObserver`):**
   - *Why:* Decouples `IngredientInventory` from telemetry/alerting transports (console, MQTT, test recorders).

---

## 5. Runnable Code Layout

- `src/enums.py` — `CoffeeStateType`, `IngredientType`, `BeverageType`, exceptions.
- `src/models.py` — `LowIngredientAlert`, `BrewReceipt`.
- `src/beverages.py` — `Beverage`, base drinks, and `BeverageDecorator` subclasses.
- `src/inventory.py` — Thread-safe `IngredientInventory` with atomic `consume()` & alert observers.
- `src/states.py` — `CoffeeMachineState` and concrete states.
- `src/coffee_machine.py` — `CoffeeVendingMachine` orchestrator.
- `src/main.py` — End-to-end simulation.
- `src/test_coffee_machine.py` — `unittest` suite.

---

## 6. Concurrency Invariants, Edge Cases & Extensions

- **Thread Safety:** `CoffeeVendingMachine` uses `threading.RLock()` and `IngredientInventory` uses `threading.Lock()`.
- **Edge Cases:**
  - Selecting a beverage whose ingredients are insufficient raises `InsufficientIngredientError` immediately without locking the machine in `OrderSelectedState`.
  - Insufficient payment raises `InsufficientPaymentError` and retains paid balance or allows cancellation.
