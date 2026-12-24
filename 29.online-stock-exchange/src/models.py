import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enums import OrderStatus, OrderType, Side


@dataclass
class Order:
    user_id: str
    symbol: str
    side: Side
    order_type: OrderType
    quantity: int
    price: Decimal | None = None  # Required for LIMIT orders
    order_id: str = field(default_factory=lambda: f"ord_{uuid.uuid4().hex[:8]}")
    filled_qty: int = 0
    status: OrderStatus = OrderStatus.OPEN

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError("quantity must be > 0")
        if self.order_type == OrderType.LIMIT and (self.price is None or self.price <= 0):
            raise ValueError("LIMIT order requires positive price")

    @property
    def remaining_qty(self) -> int:
        return self.quantity - self.filled_qty


@dataclass(frozen=True)
class Trade:
    symbol: str
    buy_order_id: str
    sell_order_id: str
    price: Decimal
    quantity: int
    trade_id: str = field(default_factory=lambda: f"trd_{uuid.uuid4().hex[:8]}")
    executed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
