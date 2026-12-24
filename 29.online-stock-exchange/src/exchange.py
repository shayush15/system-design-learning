import threading
from models import Order, Trade
from order_book import OrderBook


class StockExchange:
    def __init__(self):
        self._lock = threading.Lock()
        self._books: dict[str, OrderBook] = {}

    def _get_book(self, symbol: str) -> OrderBook:
        with self._lock:
            if symbol not in self._books:
                self._books[symbol] = OrderBook(symbol)
            return self._books[symbol]

    def place_order(self, order: Order) -> list[Trade]:
        return self._get_book(order.symbol).submit(order)

    def cancel_order(self, symbol: str, order_id: str) -> bool:
        return self._get_book(symbol).cancel(order_id)
