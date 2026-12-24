import unittest
from decimal import Decimal
from enums import OrderStatus, OrderType, Side
from exchange import StockExchange
from models import Order


class TestStockExchange(unittest.TestCase):
    def test_price_time_priority_partial_fill_and_cancel(self):
        ex = StockExchange()
        s1 = Order("seller1", "MSFT", Side.SELL, OrderType.LIMIT, 5, Decimal("400.00"))
        s2 = Order("seller2", "MSFT", Side.SELL, OrderType.LIMIT, 5, Decimal("400.00"))
        s3 = Order("seller3", "MSFT", Side.SELL, OrderType.LIMIT, 5, Decimal("405.00"))
        ex.place_order(s1)
        ex.place_order(s2)
        ex.place_order(s3)

        buy = Order("buyer", "MSFT", Side.BUY, OrderType.LIMIT, 7, Decimal("401.00"))
        trades = ex.place_order(buy)
        self.assertEqual(len(trades), 2)
        self.assertEqual(trades[0].sell_order_id, s1.order_id)  # time priority at $400
        self.assertEqual(trades[0].quantity, 5)
        self.assertEqual(trades[1].sell_order_id, s2.order_id)
        self.assertEqual(trades[1].quantity, 2)
        self.assertEqual(buy.status, OrderStatus.FILLED)
        self.assertEqual(s2.status, OrderStatus.PARTIAL)

        self.assertTrue(ex.cancel_order("MSFT", s3.order_id))
        self.assertEqual(s3.status, OrderStatus.CANCELLED)


if __name__ == "__main__":
    unittest.main()
