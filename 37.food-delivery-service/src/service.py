import threading
from decimal import Decimal
from enums import DeliveryOrderStatus
from models import Courier, DeliveryOrder, Restaurant


_TRANSITIONS = {
    DeliveryOrderStatus.PLACED: {DeliveryOrderStatus.CONFIRMED, DeliveryOrderStatus.CANCELLED},
    DeliveryOrderStatus.CONFIRMED: {DeliveryOrderStatus.PREPARING, DeliveryOrderStatus.CANCELLED},
    DeliveryOrderStatus.PREPARING: {DeliveryOrderStatus.PICKED_UP},
    DeliveryOrderStatus.PICKED_UP: {DeliveryOrderStatus.DELIVERED},
    DeliveryOrderStatus.DELIVERED: set(),
    DeliveryOrderStatus.CANCELLED: set(),
}


class FoodDeliveryService:
    def __init__(self):
        self._lock = threading.Lock()
        self._restaurants: dict[str, Restaurant] = {}
        self._couriers: dict[str, Courier] = {}
        self._orders: dict[str, DeliveryOrder] = {}

    def add_restaurant(self, restaurant: Restaurant) -> None:
        with self._lock:
            self._restaurants[restaurant.restaurant_id] = restaurant

    def add_courier(self, courier: Courier) -> None:
        with self._lock:
            self._couriers[courier.courier_id] = courier

    def place_order(self, customer_id: str, restaurant_id: str, items: list[tuple[str, int]]) -> DeliveryOrder:
        if not items:
            raise ValueError("Order items required")
        with self._lock:
            rest = self._restaurants[restaurant_id]
            total = Decimal("0.00")
            for item_name, qty in items:
                if qty <= 0 or item_name not in rest.menu:
                    raise ValueError(f"Invalid menu item: {item_name}")
                total += rest.menu[item_name] * Decimal(qty)
            order = DeliveryOrder(customer_id, restaurant_id, list(items), total.quantize(Decimal("0.01")))
            self._orders[order.order_id] = order
            return order

    def assign_nearest_courier(self, order_id: str) -> Courier:
        with self._lock:
            order = self._orders[order_id]
            rest = self._restaurants[order.restaurant_id]
            free = [c for c in self._couriers.values() if c.available]
            if not free:
                raise RuntimeError("No available couriers")
            nearest = min(free, key=lambda c: c.location.distance_to(rest.location))
            nearest.available = False
            order.courier_id = nearest.courier_id
            return nearest

    def advance_status(self, order_id: str, new_status: DeliveryOrderStatus) -> DeliveryOrder:
        with self._lock:
            order = self._orders[order_id]
            if new_status not in _TRANSITIONS[order.status]:
                raise ValueError(f"Invalid transition {order.status.value} -> {new_status.value}")
            order.status = new_status
            if new_status == DeliveryOrderStatus.DELIVERED and order.courier_id:
                self._couriers[order.courier_id].available = True
            return order
