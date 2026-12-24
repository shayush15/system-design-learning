from typing import Dict

from enums import InvalidRackError, OutOfStockError
from models import Product, RackSlot


class InventoryManager:
    """Manages rack slots, stock counts, and restocking."""

    def __init__(self) -> None:
        self._racks: Dict[str, RackSlot] = {}

    def add_rack(
        self, rack_code: str, product: Product, quantity: int, capacity: int = 10
    ) -> None:
        self._racks[rack_code] = RackSlot(
            rack_code=rack_code,
            product=product,
            quantity=quantity,
            capacity=capacity,
        )

    def get_rack(self, rack_code: str) -> RackSlot:
        rack = self._racks.get(rack_code)
        if rack is None:
            raise InvalidRackError(f"Unknown rack code: {rack_code}")
        return rack

    def assert_available(self, rack_code: str) -> RackSlot:
        rack = self.get_rack(rack_code)
        if rack.quantity <= 0:
            raise OutOfStockError(f"Rack {rack_code} ({rack.product.name}) is empty.")
        return rack

    def deduct(self, rack_code: str) -> RackSlot:
        rack = self.assert_available(rack_code)
        rack.quantity -= 1
        return rack

    def restock(self, rack_code: str, quantity: int) -> RackSlot:
        if quantity <= 0:
            raise ValueError("Restock quantity must be positive.")
        rack = self.get_rack(rack_code)
        if rack.quantity + quantity > rack.capacity:
            raise ValueError(
                f"Cannot exceed rack {rack_code} capacity ({rack.capacity})."
            )
        rack.quantity += quantity
        return rack

    def total_items(self) -> int:
        return sum(r.quantity for r in self._racks.values())

    def snapshot(self) -> Dict[str, int]:
        return {code: slot.quantity for code, slot in self._racks.items()}
