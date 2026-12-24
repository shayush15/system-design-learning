from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    unit_price: Decimal


@dataclass
class CartItem:
    product: Product
    quantity: int

    @property
    def subtotal(self) -> Decimal:
        return (self.product.unit_price * Decimal(self.quantity)).quantize(Decimal("0.01"))
