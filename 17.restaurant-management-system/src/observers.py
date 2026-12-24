import threading
from abc import ABC, abstractmethod
from models import Order


class KitchenObserver(ABC):
    @abstractmethod
    def on_order_event(self, order: Order) -> None:
        pass


class KitchenDisplaySystem(KitchenObserver):
    def __init__(self, verbose: bool = False):
        self._verbose = verbose
        self._lock = threading.Lock()
        self.events: list[tuple[str, str]] = []

    def on_order_event(self, order: Order) -> None:
        with self._lock:
            self.events.append((order.order_id, order.status.value))
        if self._verbose:
            print(f"[KDS] Order {order.order_id} (Table {order.table_id}) -> {order.status.value}")
