import unittest
from decimal import Decimal
from models import Product
from service import AmazonCheckoutService


class TestAmazon(unittest.TestCase):
    def test_saga_compensation_and_idempotency(self):
        svc = AmazonCheckoutService(payment_should_succeed=False)
        svc.add_product(Product("S1", "Echo", Decimal("49.99")), stock=3)
        with self.assertRaises(RuntimeError):
            svc.place_order("u1", [("S1", 2)], "k1")
        self.assertEqual(svc._stock["S1"], 3)  # Compensated!

        svc.payment_should_succeed = True
        o1 = svc.place_order("u1", [("S1", 2)], "k2")
        o2 = svc.place_order("u1", [("S1", 2)], "k2")
        self.assertEqual(o1.order_id, o2.order_id)
        self.assertEqual(svc._stock["S1"], 1)


if __name__ == "__main__":
    unittest.main()
