import threading
from decimal import Decimal
from typing import Dict

from change_maker import CashBox
from enums import Denomination, MachineStateType
from inventory import InventoryManager
from models import DispenseReceipt
from states import IdleState, OutOfStockState, VendingState


class VendingMachine:
    """Thread-safe Vending Machine orchestrator using State Pattern."""

    def __init__(self, inventory: InventoryManager, cash_box: CashBox) -> None:
        self.inventory = inventory
        self.cash_box = cash_box
        self._lock = threading.RLock()
        self._pending: Dict[Denomination, int] = {}
        self._state: VendingState = (
            IdleState() if inventory.total_items() > 0 else OutOfStockState()
        )

    @property
    def state(self) -> MachineStateType:
        with self._lock:
            return self._state.state_type

    @property
    def inserted_amount(self) -> Decimal:
        with self._lock:
            return sum(
                (d.value * qty for d, qty in self._pending.items()),
                Decimal("0"),
            )

    def transition_to(self, new_state: VendingState) -> None:
        self._state = new_state

    def add_inserted(self, denom: Denomination) -> None:
        self._pending[denom] = self._pending.get(denom, 0) + 1

    def pending_denominations(self) -> Dict[Denomination, int]:
        return dict(self._pending)

    def clear_inserted(self) -> Dict[Denomination, int]:
        snapshot = dict(self._pending)
        self._pending.clear()
        return snapshot

    def insert_money(self, denom: Denomination) -> Decimal:
        with self._lock:
            return self._state.insert_money(self, denom)

    def select_product(self, rack_code: str) -> DispenseReceipt:
        with self._lock:
            return self._state.select_product(self, rack_code)

    def cancel_and_refund(self) -> Dict[Denomination, int]:
        with self._lock:
            return self._state.cancel_and_refund(self)

    def restock(self, rack_code: str, quantity: int) -> None:
        with self._lock:
            self._state.restock(self, rack_code, quantity)
