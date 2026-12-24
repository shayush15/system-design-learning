from decimal import Decimal
from models import Product
from service import AmazonCheckoutService


def run_demo() -> None:
    print("=== Amazon Checkout Saga Simulation ===")
    svc = AmazonCheckoutService()
    svc.add_product(Product("SKU1", "Kindle Paperwhite", Decimal("149.99")), stock=5)
    order = svc.place_order("u1", [("SKU1", 2)], idempotency_key="chk_01")
    print(f"Order {order.order_id} confirmed: ${order.total} | Remaining stock: {svc._stock['SKU1']}")


if __name__ == "__main__":
    run_demo()
