from decimal import Decimal
from discounts import BasePriceCalculator, FlatCouponDecorator, PercentDiscountDecorator
from models import Product
from service import CartService


def run_demo() -> None:
    print("=== Shopping Cart Simulation ===")
    svc = CartService()
    kb = Product("SKU-1", "Mechanical Keyboard", Decimal("120.00"))
    svc.add_item("guest_1", kb, 1)
    svc.merge_carts("guest_1", "user_42")
    calc = FlatCouponDecorator(PercentDiscountDecorator(BasePriceCalculator(), Decimal("10")), Decimal("15.00"), min_spend=Decimal("50"))
    print("Final total (10% off then $15 coupon):", svc.calculate_total("user_42", calc))


if __name__ == "__main__":
    run_demo()
