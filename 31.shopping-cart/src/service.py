import threading
from decimal import Decimal
from discounts import BasePriceCalculator, PriceCalculator
from models import CartItem, Product


class CartService:
    def __init__(self):
        self._lock = threading.Lock()
        self._carts: dict[str, dict[str, CartItem]] = {}

    def add_item(self, cart_id: str, product: Product, quantity: int = 1) -> None:
        if quantity <= 0:
            raise ValueError("quantity must be > 0")
        with self._lock:
            cart = self._carts.setdefault(cart_id, {})
            if product.sku in cart:
                cart[product.sku].quantity += quantity
            else:
                cart[product.sku] = CartItem(product=product, quantity=quantity)

    def remove_item(self, cart_id: str, sku: str) -> None:
        with self._lock:
            self._carts.get(cart_id, {}).pop(sku, None)

    def merge_carts(self, guest_cart_id: str, user_cart_id: str) -> None:
        with self._lock:
            guest = self._carts.pop(guest_cart_id, {})
            user = self._carts.setdefault(user_cart_id, {})
            for sku, item in guest.items():
                if sku in user:
                    user[sku].quantity += item.quantity
                else:
                    user[sku] = CartItem(product=item.product, quantity=item.quantity)

    def calculate_total(self, cart_id: str, calculator: PriceCalculator | None = None) -> Decimal:
        calc = calculator or BasePriceCalculator()
        with self._lock:
            items = list(self._carts.get(cart_id, {}).values())
        return calc.total(items)
