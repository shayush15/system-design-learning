import threading
from decimal import Decimal
from models import Order, OrderLine, Product


class AmazonCheckoutService:
    """Checkout Saga orchestrator with inventory reservation & compensating rollback."""

    def __init__(self, payment_should_succeed: bool = True):
        self._lock = threading.Lock()
        self._catalog: dict[str, Product] = {}
        self._stock: dict[str, int] = {}
        self._orders: dict[str, Order] = {}
        self._idempotency: dict[str, Order] = {}
        self.payment_should_succeed = payment_should_succeed

    def add_product(self, product: Product, stock: int) -> None:
        with self._lock:
            self._catalog[product.sku] = product
            self._stock[product.sku] = stock

    def search_catalog(self, query: str) -> list[Product]:
        q = query.strip().lower()
        with self._lock:
            return [p for p in self._catalog.values() if q in p.title.lower()]

    def place_order(self, user_id: str, items: list[tuple[str, int]], idempotency_key: str) -> Order:
        with self._lock:
            if idempotency_key in self._idempotency:
                return self._idempotency[idempotency_key]

            lines: list[OrderLine] = []
            total = Decimal("0.00")
            # Step 1: Validate & reserve stock atomically
            for sku, qty in items:
                if qty <= 0 or self._stock.get(sku, 0) < qty:
                    raise ValueError(f"Insufficient stock for {sku}")
                prod = self._catalog[sku]
                lines.append(OrderLine(sku, qty, prod.price))
                total += prod.price * Decimal(qty)
            for sku, qty in items:
                self._stock[sku] -= qty

        # Step 2: External payment call (outside inventory lock)
        if not self.payment_should_succeed:
            # Compensating action: release reserved stock!
            with self._lock:
                for sku, qty in items:
                    self._stock[sku] += qty
            raise RuntimeError("Payment failed; reserved inventory released")

        with self._lock:
            order = Order(user_id=user_id, lines=lines, total=total.quantize(Decimal("0.01")))
            self._orders[order.order_id] = order
            self._idempotency[idempotency_key] = order
            return order
