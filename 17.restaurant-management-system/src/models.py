import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enums import MenuCategory, OrderStatus, ReservationStatus, TableStatus


@dataclass(frozen=True)
class MenuItem:
    item_id: str
    name: str
    price: Decimal
    category: MenuCategory
    available: bool = True


@dataclass(frozen=True)
class OrderItem:
    menu_item: MenuItem
    quantity: int

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError("quantity must be > 0")

    @property
    def subtotal(self) -> Decimal:
        return (self.menu_item.price * Decimal(self.quantity)).quantize(Decimal("0.01"))


@dataclass
class Table:
    table_id: str
    capacity: int
    status: TableStatus = TableStatus.AVAILABLE


@dataclass
class Reservation:
    table_id: str
    guest_name: str
    party_size: int
    start_time: datetime
    end_time: datetime
    reservation_id: str = field(default_factory=lambda: f"res_{uuid.uuid4().hex[:8]}")
    status: ReservationStatus = ReservationStatus.CONFIRMED


@dataclass
class Order:
    table_id: str
    items: list[OrderItem]
    order_id: str = field(default_factory=lambda: f"ord_{uuid.uuid4().hex[:8]}")
    status: OrderStatus = OrderStatus.PLACED
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def subtotal(self) -> Decimal:
        return sum((i.subtotal for i in self.items), Decimal("0.00")).quantize(Decimal("0.01"))
