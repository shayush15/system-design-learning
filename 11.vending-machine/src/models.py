from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict

from enums import Denomination


@dataclass(frozen=True)
class Product:
    product_id: str
    name: str
    price: Decimal


@dataclass
class RackSlot:
    rack_code: str
    product: Product
    quantity: int
    capacity: int = 10

    def __post_init__(self) -> None:
        if self.quantity < 0 or self.quantity > self.capacity:
            raise ValueError(
                f"Invalid quantity {self.quantity} for capacity {self.capacity}"
            )


@dataclass(frozen=True)
class DispenseReceipt:
    rack_code: str
    product: Product
    paid_amount: Decimal
    change_amount: Decimal
    change_breakdown: Dict[Denomination, int]
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
