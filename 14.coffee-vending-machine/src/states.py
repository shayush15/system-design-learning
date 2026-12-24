from abc import ABC, abstractmethod
from decimal import Decimal
from typing import TYPE_CHECKING

from beverages import Beverage
from enums import (
    CoffeeStateType,
    IngredientType,
    InsufficientIngredientError,
    InsufficientPaymentError,
    InvalidStateError,
)
from models import BrewReceipt

if TYPE_CHECKING:
    from coffee_machine import CoffeeVendingMachine


class CoffeeMachineState(ABC):
    state_type: CoffeeStateType

    @abstractmethod
    def select_beverage(
        self, ctx: "CoffeeVendingMachine", beverage: Beverage
    ) -> Decimal:
        pass

    @abstractmethod
    def insert_payment(self, ctx: "CoffeeVendingMachine", amount: Decimal) -> Decimal:
        pass

    @abstractmethod
    def brew(self, ctx: "CoffeeVendingMachine") -> BrewReceipt:
        pass

    @abstractmethod
    def cancel(self, ctx: "CoffeeVendingMachine") -> Decimal:
        pass

    @abstractmethod
    def refill(
        self, ctx: "CoffeeVendingMachine", ingredient: IngredientType, qty: int
    ) -> None:
        pass


class IdleState(CoffeeMachineState):
    state_type = CoffeeStateType.IDLE

    def select_beverage(
        self, ctx: "CoffeeVendingMachine", beverage: Beverage
    ) -> Decimal:
        recipe = beverage.recipe()
        if not ctx.inventory.has_sufficient(recipe):
            raise InsufficientIngredientError(
                f"Insufficient ingredients for {beverage.description()}."
            )
        ctx.selected_beverage = beverage
        ctx.paid_amount = Decimal("0.00")
        ctx.transition_to(OrderSelectedState())
        return beverage.cost()

    def insert_payment(self, ctx: "CoffeeVendingMachine", amount: Decimal) -> Decimal:
        raise InvalidStateError("Select a beverage before inserting payment.")

    def brew(self, ctx: "CoffeeVendingMachine") -> BrewReceipt:
        raise InvalidStateError("Select a beverage and pay before brewing.")

    def cancel(self, ctx: "CoffeeVendingMachine") -> Decimal:
        raise InvalidStateError("No active order to cancel.")

    def refill(
        self, ctx: "CoffeeVendingMachine", ingredient: IngredientType, qty: int
    ) -> None:
        ctx.inventory.refill(ingredient, qty)


class OrderSelectedState(CoffeeMachineState):
    state_type = CoffeeStateType.ORDER_SELECTED

    def select_beverage(
        self, ctx: "CoffeeVendingMachine", beverage: Beverage
    ) -> Decimal:
        raise InvalidStateError("Order already selected; cancel first to change.")

    def insert_payment(self, ctx: "CoffeeVendingMachine", amount: Decimal) -> Decimal:
        if amount <= Decimal("0.00"):
            raise ValueError("Payment amount must be positive.")
        assert ctx.selected_beverage is not None
        ctx.paid_amount += amount
        if ctx.paid_amount >= ctx.selected_beverage.cost():
            ctx.transition_to(PaidState())
        return ctx.paid_amount

    def brew(self, ctx: "CoffeeVendingMachine") -> BrewReceipt:
        assert ctx.selected_beverage is not None
        raise InsufficientPaymentError(
            f"Paid {ctx.paid_amount} < required {ctx.selected_beverage.cost()}."
        )

    def cancel(self, ctx: "CoffeeVendingMachine") -> Decimal:
        refund = ctx.paid_amount
        ctx.selected_beverage = None
        ctx.paid_amount = Decimal("0.00")
        ctx.transition_to(IdleState())
        return refund

    def refill(
        self, ctx: "CoffeeVendingMachine", ingredient: IngredientType, qty: int
    ) -> None:
        raise InvalidStateError("Cannot refill while an order is in progress.")


class PaidState(CoffeeMachineState):
    state_type = CoffeeStateType.PAID

    def select_beverage(
        self, ctx: "CoffeeVendingMachine", beverage: Beverage
    ) -> Decimal:
        raise InvalidStateError("Order already paid; brew or cancel.")

    def insert_payment(self, ctx: "CoffeeVendingMachine", amount: Decimal) -> Decimal:
        if amount <= Decimal("0.00"):
            raise ValueError("Payment amount must be positive.")
        ctx.paid_amount += amount
        return ctx.paid_amount

    def brew(self, ctx: "CoffeeVendingMachine") -> BrewReceipt:
        assert ctx.selected_beverage is not None
        beverage = ctx.selected_beverage
        recipe = beverage.recipe()
        cost = beverage.cost()
        paid = ctx.paid_amount

        ctx.transition_to(BrewingState())
        try:
            ctx.inventory.consume(recipe)
            change = paid - cost
            receipt = BrewReceipt(
                description=beverage.description(),
                total_cost=cost,
                paid_amount=paid,
                change_returned=change,
                ingredients_used=recipe,
            )
            ctx.selected_beverage = None
            ctx.paid_amount = Decimal("0.00")
            if ctx.inventory.snapshot().get(IngredientType.CUP, 0) == 0:
                ctx.transition_to(OutOfIngredientsState())
            else:
                ctx.transition_to(IdleState())
            return receipt
        except InsufficientIngredientError:
            # Atomic rollback: keep machine healthy or mark out of ingredients, refund payment
            ctx.selected_beverage = None
            ctx.paid_amount = Decimal("0.00")
            ctx.transition_to(IdleState())
            raise

    def cancel(self, ctx: "CoffeeVendingMachine") -> Decimal:
        refund = ctx.paid_amount
        ctx.selected_beverage = None
        ctx.paid_amount = Decimal("0.00")
        ctx.transition_to(IdleState())
        return refund

    def refill(
        self, ctx: "CoffeeVendingMachine", ingredient: IngredientType, qty: int
    ) -> None:
        raise InvalidStateError("Cannot refill while an order is paid.")


class BrewingState(CoffeeMachineState):
    state_type = CoffeeStateType.BREWING

    def select_beverage(
        self, ctx: "CoffeeVendingMachine", beverage: Beverage
    ) -> Decimal:
        raise InvalidStateError("Brewing in progress.")

    def insert_payment(self, ctx: "CoffeeVendingMachine", amount: Decimal) -> Decimal:
        raise InvalidStateError("Brewing in progress.")

    def brew(self, ctx: "CoffeeVendingMachine") -> BrewReceipt:
        raise InvalidStateError("Brewing already in progress.")

    def cancel(self, ctx: "CoffeeVendingMachine") -> Decimal:
        raise InvalidStateError("Cannot cancel while brewing.")

    def refill(
        self, ctx: "CoffeeVendingMachine", ingredient: IngredientType, qty: int
    ) -> None:
        raise InvalidStateError("Cannot refill while brewing.")


class OutOfIngredientsState(CoffeeMachineState):
    state_type = CoffeeStateType.OUT_OF_INGREDIENTS

    def select_beverage(
        self, ctx: "CoffeeVendingMachine", beverage: Beverage
    ) -> Decimal:
        raise InvalidStateError("Machine is out of cups/ingredients. Refill required.")

    def insert_payment(self, ctx: "CoffeeVendingMachine", amount: Decimal) -> Decimal:
        raise InvalidStateError("Machine is out of cups/ingredients. Refill required.")

    def brew(self, ctx: "CoffeeVendingMachine") -> BrewReceipt:
        raise InvalidStateError("Machine is out of cups/ingredients. Refill required.")

    def cancel(self, ctx: "CoffeeVendingMachine") -> Decimal:
        raise InvalidStateError("No active order.")

    def refill(
        self, ctx: "CoffeeVendingMachine", ingredient: IngredientType, qty: int
    ) -> None:
        ctx.inventory.refill(ingredient, qty)
        if ctx.inventory.snapshot().get(IngredientType.CUP, 0) > 0:
            ctx.transition_to(IdleState())
