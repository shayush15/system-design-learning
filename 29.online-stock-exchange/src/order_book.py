import heapq
import itertools
import threading
from decimal import Decimal
from enums import OrderStatus, OrderType, Side
from models import Order, Trade


class OrderBook:
    """Price-Time Priority Limit Order Book using max-heap bids and min-heap asks."""

    def __init__(self, symbol: str):
        self.symbol = symbol
        self._lock = threading.Lock()
        self._seq = itertools.count(1)
        self._bids: list[tuple[Decimal, int, str]] = []  # (-price, seq, order_id)
        self._asks: list[tuple[Decimal, int, str]] = []  # (price, seq, order_id)
        self._orders: dict[str, Order] = {}
        self.trades: list[Trade] = []

    def _clean_top(self, heap: list) -> Order | None:
        while heap:
            _, _, oid = heap[0]
            order = self._orders.get(oid)
            if order and order.status in (OrderStatus.OPEN, OrderStatus.PARTIAL) and order.remaining_qty > 0:
                return order
            heapq.heappop(heap)
        return None

    def submit(self, order: Order) -> list[Trade]:
        if order.symbol != self.symbol:
            raise ValueError("Symbol mismatch")
        executed: list[Trade] = []
        with self._lock:
            self._orders[order.order_id] = order
            if order.side == Side.BUY:
                while order.remaining_qty > 0:
                    best_ask = self._clean_top(self._asks)
                    if not best_ask:
                        break
                    if order.order_type == OrderType.LIMIT and order.price < best_ask.price:
                        break
                    qty = min(order.remaining_qty, best_ask.remaining_qty)
                    trade_price = best_ask.price
                    order.filled_qty += qty
                    best_ask.filled_qty += qty
                    best_ask.status = OrderStatus.FILLED if best_ask.remaining_qty == 0 else OrderStatus.PARTIAL
                    order.status = OrderStatus.FILLED if order.remaining_qty == 0 else OrderStatus.PARTIAL
                    t = Trade(self.symbol, order.order_id, best_ask.order_id, trade_price, qty)
                    executed.append(t)
                    self.trades.append(t)
                if order.remaining_qty > 0 and order.order_type == OrderType.LIMIT:
                    heapq.heappush(self._bids, (-order.price, next(self._seq), order.order_id))
                elif order.remaining_qty > 0 and order.order_type == OrderType.MARKET:
                    order.status = OrderStatus.CANCELLED if order.filled_qty == 0 else OrderStatus.PARTIAL
            else:
                while order.remaining_qty > 0:
                    best_bid = self._clean_top(self._bids)
                    if not best_bid:
                        break
                    if order.order_type == OrderType.LIMIT and order.price > best_bid.price:
                        break
                    qty = min(order.remaining_qty, best_bid.remaining_qty)
                    trade_price = best_bid.price
                    order.filled_qty += qty
                    best_bid.filled_qty += qty
                    best_bid.status = OrderStatus.FILLED if best_bid.remaining_qty == 0 else OrderStatus.PARTIAL
                    order.status = OrderStatus.FILLED if order.remaining_qty == 0 else OrderStatus.PARTIAL
                    t = Trade(self.symbol, best_bid.order_id, order.order_id, trade_price, qty)
                    executed.append(t)
                    self.trades.append(t)
                if order.remaining_qty > 0 and order.order_type == OrderType.LIMIT:
                    heapq.heappush(self._asks, (order.price, next(self._seq), order.order_id))
                elif order.remaining_qty > 0 and order.order_type == OrderType.MARKET:
                    order.status = OrderStatus.CANCELLED if order.filled_qty == 0 else OrderStatus.PARTIAL
        return executed

    def cancel(self, order_id: str) -> bool:
        with self._lock:
            order = self._orders.get(order_id)
            if not order or order.status in (OrderStatus.FILLED, OrderStatus.CANCELLED):
                return False
            order.status = OrderStatus.CANCELLED
            return True
