import threading
from decimal import Decimal
from typing import Optional

from bank_service import BankGateway
from dispenser import CashDispenser
from enums import ATMStateType
from models import ATMReceipt
from states import ATMState, IdleState, OutOfServiceState


class ATMController:
    """Thread-safe ATM terminal orchestrator using State + Chain of Responsibility."""

    def __init__(
        self,
        atm_id: str,
        bank: BankGateway,
        dispenser: CashDispenser,
    ) -> None:
        self.atm_id = atm_id
        self.bank = bank
        self.dispenser = dispenser
        self._lock = threading.RLock()
        self._state: ATMState = IdleState()
        self.current_card_number: Optional[str] = None

    @property
    def state(self) -> ATMStateType:
        with self._lock:
            return self._state.state_type

    def transition_to(self, new_state: ATMState) -> None:
        self._state = new_state

    def insert_card(self, card_number: str) -> None:
        with self._lock:
            self._state.insert_card(self, card_number)

    def enter_pin(self, pin: str) -> None:
        with self._lock:
            self._state.enter_pin(self, pin)

    def check_balance(self) -> Decimal:
        with self._lock:
            return self._state.check_balance(self)

    def withdraw(self, amount: Decimal, idempotency_key: str) -> ATMReceipt:
        with self._lock:
            return self._state.withdraw(self, amount, idempotency_key)

    def eject_card(self) -> None:
        with self._lock:
            self._state.eject_card(self)

    def set_out_of_service(self, reason: str) -> None:
        with self._lock:
            self.current_card_number = None
            self.transition_to(OutOfServiceState(reason))

    def restore_service(self) -> None:
        with self._lock:
            self.dispenser.simulate_jam = False
            self.current_card_number = None
            self.transition_to(IdleState())
