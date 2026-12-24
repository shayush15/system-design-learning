import unittest
from decimal import Decimal
from discounts import BasePriceCalculator, FlatCouponDecorator, PercentDiscountDecorator
from models import Product
from service import CartService


class TestCart(unittest.TestCase):
    def test_merge_and_stacked_discounts(self):
        svc = CartService()
        p = Product("S1", "Mouse", Decimal("50.00"))
        svc.add_item("guest", p, 1)
        svc.add_item("user", p, 1)
        svc.merge_carts("guest", "user")

        calc = FlatCouponDecorator(
            PercentDiscountDecorator(BasePriceCalculator(), Decimal("10")),
            Decimal("10.00"),
            min_spend=Decimal("50.00"),
        )
        # 2 * 50 = 100 -> 10% off = 90 -> -$10 = 80.00
        self.assertEqual(svc.calculate_total("user", calc), Decimal("80.00"))


if __name__ == "__main__":
    unittest.main()
