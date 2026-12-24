import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from billing import SplitEvenlyBillingStrategy
from enums import MenuCategory, OrderStatus, TableStatus
from models import MenuItem, Table
from observers import KitchenDisplaySystem
from service import RestaurantService


class TestRestaurant(unittest.TestCase):
    def _setup(self):
        svc = RestaurantService()
        kds = KitchenDisplaySystem()
        svc.add_observer(kds)
        svc.add_table(Table("T1", capacity=4))
        svc.add_menu_item(MenuItem("M1", "Pasta", Decimal("15.00"), MenuCategory.MAIN))
        return svc, kds

    def test_reservation_overlap_rejected_and_concurrent_safe(self):
        svc, _ = self._setup()
        start = datetime(2026, 12, 25, 19, 0, tzinfo=timezone.utc)
        end = start + timedelta(hours=2)

        def try_book(i: int):
            try:
                svc.reserve_table("T1", f"Guest-{i}", 2, start, end)
                return "OK"
            except ValueError:
                return "CONFLICT"

        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(try_book, range(8)))
        self.assertEqual(outcomes.count("OK"), 1)
        self.assertEqual(outcomes.count("CONFLICT"), 7)

    def test_order_lifecycle_kds_and_penny_exact_split(self):
        svc, kds = self._setup()
        order = svc.place_order("T1", [("M1", 1)])
        svc.advance_order(order.order_id, OrderStatus.PREPARING)
        svc.advance_order(order.order_id, OrderStatus.READY)
        svc.advance_order(order.order_id, OrderStatus.SERVED)

        split = SplitEvenlyBillingStrategy(diners=3, tax_rate=Decimal("0.08"))
        shares = split.calculate_per_person(order, tip_percent=Decimal("10"))
        total = svc.settle_bill(order.order_id, split, tip_percent=Decimal("10"))
        self.assertEqual(sum(shares), total)
        self.assertEqual(svc._tables["T1"].status, TableStatus.AVAILABLE)
        self.assertEqual(len(kds.events), 5)


if __name__ == "__main__":
    unittest.main()
