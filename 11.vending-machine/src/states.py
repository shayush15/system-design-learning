from abc import ABC, abstractmethod
from decimal import Decimal
from typing import TYPE_CHECKING, Dict

from enums import (
    Denomination,
    InsufficientChangeError,
    InsufficientFundsError,
    InvalidStateError,
    MachineStateType,
)
from models import DispenseReceipt

if TYPE_CHECKING:
    from vending_service import VendingMachine


class VendingState(ABC):
    state_type: MachineStateType

    @abstractmethod
    def insert_money(self, ctx: "VendingMachine", denom: Denomination) -> Decimal:
        pass

    @abstractmethod
    def select_product(self, ctx: "VendingMachine", rack_code: str) -> DispenseReceipt:
        pass

    @abstractmethod
    def cancel_and_refund(self, ctx: "VendingMachine") -> Dict[Denomination, int]:
        pass

    @abstractmethod
    def restock(self, ctx: "VendingMachine", rack_code: str, quantity: int) -> None:
        pass


class IdleState(VendingState):
    state_type = MachineStateType.IDLE

    def insert_money(self, ctx: "VendingMachine", denom: Denomination) -> Decimal:
        ctx.add_inserted(denom)
        ctx.transition_to(HasMoneyState())
        return ctx.inserted_amount

    def select_product(self, ctx: "VendingMachine", rack_code: str) -> DispenseReceipt:
        raise InvalidStateError("Insert money before selecting a product.")

    def cancel_and_refund(self, ctx: "VendingMachine") -> Dict[Denomination, int]:
        raise InvalidStateError("No money inserted to refund.")

    def restock(self, ctx: "VendingMachine", rack_code: str, quantity: int) -> None:
        ctx.inventory.restock(rack_code, quantity)


class HasMoneyState(VendingState):
    state_type = MachineStateType.HAS_MONEY

    def insert_money(self, ctx: "VendingMachine", denom: Denomination) -> Decimal:
        ctx.add_inserted(denom)
        return ctx.inserted_amount

    def select_product(self, ctx: "VendingMachine", rack_code: str) -> DispenseReceipt:
        rack = ctx.inventory.assert_available(rack_code)
        if ctx.inserted_amount < rack.product.price:
            raise InsufficientFundsError(
                f"Inserted {ctx.inserted_amount} < price {rack.product.price}."
            )

        change_amount = ctx.inserted_amount - rack.product.price
        try:
            change_breakdown = ctx.cash_box.plan_change(
                change_amount, ctx.pending_denominations()
            )
        except InsufficientChangeError:
            # Rollback: clear pending money (refund to user) and return to Idle
            ctx.clear_inserted()
            ctx.transition_to(IdleState())
            raise

        ctx.transition_to(DispensingState())
        try:
            ctx.inventory.deduct(rack_code)
            inserted_snapshot = ctx.clear_inserted()
            ctx.cash_box.commit_transaction(inserted_snapshot, change_breakdown)

            receipt = DispenseReceipt(
                rack_code=rack_code,
                product=rack.product,
                paid_amount=rack.product.price + change_amount,
                change_amount=change_amount,
                change_breakdown=change_breakdown,
            )
            if ctx.inventory.total_items() == 0:
                ctx.transition_to(OutOfStockState())
            else:
                ctx.transition_to(IdleState())
            return receipt
        except Exception:
            # Safety fallback to Idle if unexpected error occurs
            if ctx.inventory.total_items() == 0:
                ctx.transition_to(OutOfStockState())
            else:
                ctx.transition_to(IdleState())
            raise

    def cancel_and_refund(self, ctx: "VendingMachine") -> Dict[Denomination, int]:
        refunded = ctx.clear_inserted()
        ctx.transition_to(IdleState())
        return refunded

    def restock(self, ctx: "VendingMachine", rack_code: str, quantity: int) -> None:
        raise InvalidStateError("Cannot restock while a transaction is in progress.")


class DispensingState(VendingState):
    state_type = MachineStateType.DISPENSING

    def insert_money(self, ctx: "VendingMachine", denom: Denomination) -> Decimal:
        raise InvalidStateError("Dispensing in progress.")

    def select_product(self, ctx: "VendingMachine", rack_code: str) -> DispenseReceipt:
        raise InvalidStateError("Dispensing in progress.")

    def cancel_and_refund(self, ctx: "VendingMachine") -> Dict[Denomination, int]:
        raise InvalidStateError("Cannot cancel while dispensing.")

    def restock(self, ctx: "VendingMachine", rack_code: str, quantity: int) -> None:
        raise InvalidStateError("Cannot restock while dispensing.")


class OutOfStockState(VendingState):
    state_type = MachineStateType.OUT_OF_STOCK

    def insert_money(self, ctx: "VendingMachine", denom: Denomination) -> Decimal:
        raise InvalidStateError("Machine is out of stock.")

    def select_product(self, ctx: "VendingMachine", rack_code: str) -> DispenseReceipt:
        raise InvalidStateError("Machine is out of stock.")

    def cancel_and_refund(self, ctx: "VendingMachine") -> Dict[Denomination, int]:
        raise InvalidStateError("Machine is out of stock.")

    def restock(self, ctx: "VendingMachine", rack_code: str, quantity: int) -> None:
        ctx.inventory.restock(rack_code, quantity)
        if ctx.inventory.total_items() > 0:
            ctx.transition_to(IdleState())
