import uuid
from dataclasses import dataclass, field
from decimal import Decimal
from enums import OrderStatus


@dataclass(frozen=True)
class Product:
    sku: str
    title: str
    price: Decimal


@dataclass(frozen=True)
class OrderLine:
    sku: str
    quantity: int
    unit_price: Decimal


@dataclass
class Order:
    user_id: str
    lines: list[OrderLine]
    total: Decimal
    order_id: str = field(default_factory=lambda: f"ord_{uuid.uuid4().hex[:8]}")
    status: OrderStatus = OrderStatus.CONFIRMED
