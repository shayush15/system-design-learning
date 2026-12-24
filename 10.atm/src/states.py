from abc import ABC, abstractmethod
from decimal import Decimal
from typing import TYPE_CHECKING

from enums import ATMStateType, CardLockedError, DispenserJamError, InvalidStateError, TransactionStatus
from models import ATMReceipt

if TYPE_CHECKING:
    from atm_service import ATMController


class ATMState(ABC):
    state_type: ATMStateType

    @abstractmethod
    def insert_card(self, ctx: "ATMController", card_number: str) -> None:
        pass

    @abstractmethod
    def enter_pin(self, ctx: "ATMController", pin: str) -> None:
        pass

    @abstractmethod
    def check_balance(self, ctx: "ATMController") -> Decimal:
        pass

    @abstractmethod
    def withdraw(
        self, ctx: "ATMController", amount: Decimal, idempotency_key: str
    ) -> ATMReceipt:
        pass

    @abstractmethod
    def eject_card(self, ctx: "ATMController") -> None:
        pass


class IdleState(ATMState):
    state_type = ATMStateType.IDLE

    def insert_card(self, ctx: "ATMController", card_number: str) -> None:
        ctx.bank.validate_card(card_number)
        ctx.current_card_number = card_number
        ctx.transition_to(CardInsertedState())

    def enter_pin(self, ctx: "ATMController", pin: str) -> None:
        raise InvalidStateError("Insert a card before entering PIN.")

    def check_balance(self, ctx: "ATMController") -> Decimal:
        raise InvalidStateError("Insert a card and verify PIN first.")

    def withdraw(
        self, ctx: "ATMController", amount: Decimal, idempotency_key: str
    ) -> ATMReceipt:
        raise InvalidStateError("Insert a card and verify PIN first.")

    def eject_card(self, ctx: "ATMController") -> None:
        raise InvalidStateError("No card is currently inserted.")


class CardInsertedState(ATMState):
    state_type = ATMStateType.CARD_INSERTED

    def insert_card(self, ctx: "ATMController", card_number: str) -> None:
        raise InvalidStateError("A card is already inserted.")

    def enter_pin(self, ctx: "ATMController", pin: str) -> None:
        assert ctx.current_card_number is not None
        try:
            ctx.bank.verify_pin(ctx.current_card_number, pin)
            ctx.transition_to(PinVerifiedState())
        except CardLockedError:
            # Retain/eject locked card and return ATM to Idle
            ctx.current_card_number = None
            ctx.transition_to(IdleState())
            raise

    def check_balance(self, ctx: "ATMController") -> Decimal:
        raise InvalidStateError("Verify PIN before checking balance.")

    def withdraw(
        self, ctx: "ATMController", amount: Decimal, idempotency_key: str
    ) -> ATMReceipt:
        raise InvalidStateError("Verify PIN before withdrawing.")

    def eject_card(self, ctx: "ATMController") -> None:
        ctx.current_card_number = None
        ctx.transition_to(IdleState())


class PinVerifiedState(ATMState):
    state_type = ATMStateType.PIN_VERIFIED

    def insert_card(self, ctx: "ATMController", card_number: str) -> None:
        raise InvalidStateError("A card is already inserted.")

    def enter_pin(self, ctx: "ATMController", pin: str) -> None:
        raise InvalidStateError("PIN is already verified.")

    def check_balance(self, ctx: "ATMController") -> Decimal:
        assert ctx.current_card_number is not None
        return ctx.bank.get_balance(ctx.current_card_number)

    def withdraw(
        self, ctx: "ATMController", amount: Decimal, idempotency_key: str
    ) -> ATMReceipt:
        assert ctx.current_card_number is not None
        # 1. Dry-run dispenser plan before debiting bank account
        allocation = ctx.dispenser.plan_dispense(amount)

        # 2. Authorize idempotent debit on BankGateway
        txn = ctx.bank.authorize_debit(
            card_number=ctx.current_card_number,
            atm_id=ctx.atm_id,
            amount=amount,
            idempotency_key=idempotency_key,
        )

        # 3. Transition to DispensingState and actuate physical dispenser
        ctx.transition_to(DispensingState())
        try:
            dispensed = ctx.dispenser.dispense(allocation)
            confirmed = ctx.bank.confirm_debit(txn.transaction_id)
            receipt = ATMReceipt(
                transaction_id=confirmed.transaction_id,
                atm_id=ctx.atm_id,
                card_number=ctx.current_card_number,
                amount=amount,
                dispensed_notes=dispensed,
                balance_after=confirmed.balance_after,
                status=TransactionStatus.COMPLETED,
            )
            ctx.current_card_number = None
            ctx.transition_to(IdleState())
            return receipt
        except DispenserJamError:
            # Saga compensation: reverse ledger debit and mark ATM OutOfService
            ctx.bank.reverse_debit(txn, f"{idempotency_key}-reversal")
            ctx.current_card_number = None
            ctx.transition_to(OutOfServiceState("Cash dispenser jam detected"))
            raise

    def eject_card(self, ctx: "ATMController") -> None:
        ctx.current_card_number = None
        ctx.transition_to(IdleState())


class DispensingState(ATMState):
    state_type = ATMStateType.DISPENSING

    def insert_card(self, ctx: "ATMController", card_number: str) -> None:
        raise InvalidStateError("Dispensing in progress.")

    def enter_pin(self, ctx: "ATMController", pin: str) -> None:
        raise InvalidStateError("Dispensing in progress.")

    def check_balance(self, ctx: "ATMController") -> Decimal:
        raise InvalidStateError("Dispensing in progress.")

    def withdraw(
        self, ctx: "ATMController", amount: Decimal, idempotency_key: str
    ) -> ATMReceipt:
        raise InvalidStateError("Dispensing in progress.")

    def eject_card(self, ctx: "ATMController") -> None:
        raise InvalidStateError("Cannot eject card while dispensing.")


class OutOfServiceState(ATMState):
    state_type = ATMStateType.OUT_OF_SERVICE

    def __init__(self, reason: str = "Maintenance required") -> None:
        self.reason = reason

    def insert_card(self, ctx: "ATMController", card_number: str) -> None:
        raise InvalidStateError(f"ATM is out of service: {self.reason}")

    def enter_pin(self, ctx: "ATMController", pin: str) -> None:
        raise InvalidStateError(f"ATM is out of service: {self.reason}")

    def check_balance(self, ctx: "ATMController") -> Decimal:
        raise InvalidStateError(f"ATM is out of service: {self.reason}")

    def withdraw(
        self, ctx: "ATMController", amount: Decimal, idempotency_key: str
    ) -> ATMReceipt:
        raise InvalidStateError(f"ATM is out of service: {self.reason}")

    def eject_card(self, ctx: "ATMController") -> None:
        ctx.current_card_number = None
