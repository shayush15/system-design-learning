import threading
from datetime import datetime
from decimal import Decimal
from billing import BillingStrategy, StandardBillingStrategy
from enums import OrderStatus, ReservationStatus, TableStatus
from models import MenuItem, Order, OrderItem, Reservation, Table
from observers import KitchenObserver


_VALID_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.PLACED: {OrderStatus.PREPARING, OrderStatus.CANCELLED},
    OrderStatus.PREPARING: {OrderStatus.READY, OrderStatus.CANCELLED},
    OrderStatus.READY: {OrderStatus.SERVED},
    OrderStatus.SERVED: {OrderStatus.PAID},
    OrderStatus.PAID: set(),
    OrderStatus.CANCELLED: set(),
}


class RestaurantService:
    """Thread-safe service for reservations, orders, KDS notifications, and billing."""

    def __init__(self):
        self._lock = threading.Lock()
        self._tables: dict[str, Table] = {}
        self._menu: dict[str, MenuItem] = {}
        self._orders: dict[str, Order] = {}
        self._reservations: list[Reservation] = []
        self._observers: list[KitchenObserver] = []

    def add_observer(self, observer: KitchenObserver) -> None:
        with self._lock:
            self._observers.append(observer)

    def _notify(self, order: Order) -> None:
        with self._lock:
            observers = list(self._observers)
        for obs in observers:
            obs.on_order_event(order)

    def add_table(self, table: Table) -> None:
        with self._lock:
            self._tables[table.table_id] = table

    def add_menu_item(self, item: MenuItem) -> None:
        with self._lock:
            self._menu[item.item_id] = item

    def reserve_table(
        self,
        table_id: str,
        guest_name: str,
        party_size: int,
        start_time: datetime,
        end_time: datetime,
    ) -> Reservation:
        if end_time <= start_time:
            raise ValueError("end_time must be after start_time")
        with self._lock:
            table = self._tables.get(table_id)
            if not table:
                raise ValueError(f"Unknown table: {table_id}")
            if party_size > table.capacity:
                raise ValueError(f"Party size {party_size} exceeds capacity {table.capacity}")
            for existing in self._reservations:
                if (
                    existing.table_id == table_id
                    and existing.status == ReservationStatus.CONFIRMED
                    and start_time < existing.end_time
                    and end_time > existing.start_time
                ):
                    raise ValueError(f"Table {table_id} already reserved for overlapping window")
            res = Reservation(table_id, guest_name, party_size, start_time, end_time)
            self._reservations.append(res)
            return res

    def place_order(self, table_id: str, items_qty: list[tuple[str, int]]) -> Order:
        if not items_qty:
            raise ValueError("Order must have at least one item")
        with self._lock:
            table = self._tables.get(table_id)
            if not table:
                raise ValueError(f"Unknown table: {table_id}")
            order_items: list[OrderItem] = []
            for item_id, qty in items_qty:
                menu_item = self._menu.get(item_id)
                if not menu_item or not menu_item.available:
                    raise ValueError(f"Menu item unavailable: {item_id}")
                order_items.append(OrderItem(menu_item=menu_item, quantity=qty))
            table.status = TableStatus.OCCUPIED
            order = Order(table_id=table_id, items=order_items)
            self._orders[order.order_id] = order
        self._notify(order)
        return order

    def advance_order(self, order_id: str, new_status: OrderStatus) -> Order:
        with self._lock:
            order = self._orders.get(order_id)
            if not order:
                raise ValueError(f"Order not found: {order_id}")
            if new_status not in _VALID_TRANSITIONS[order.status]:
                raise ValueError(f"Invalid transition: {order.status.value} -> {new_status.value}")
            order.status = new_status
        self._notify(order)
        return order

    def settle_bill(
        self,
        order_id: str,
        strategy: BillingStrategy | None = None,
        tip_percent: Decimal = Decimal("15"),
    ) -> Decimal:
        billing = strategy or StandardBillingStrategy()
        with self._lock:
            order = self._orders.get(order_id)
            if not order:
                raise ValueError(f"Order not found: {order_id}")
            if order.status != OrderStatus.SERVED:
                raise ValueError("Order must be SERVED before settling bill")
            total = billing.calculate_total(order, tip_percent)
            order.status = OrderStatus.PAID
            table = self._tables.get(order.table_id)
            if table:
                table.status = TableStatus.AVAILABLE
        self._notify(order)
        return total
