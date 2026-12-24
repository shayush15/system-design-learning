import unittest
from decimal import Decimal
from enums import DeliveryOrderStatus
from models import Courier, Location, Restaurant
from service import FoodDeliveryService


class TestFoodDelivery(unittest.TestCase):
    def test_nearest_courier_and_lifecycle(self):
        svc = FoodDeliveryService()
        svc.add_restaurant(Restaurant("R1", "Bistro", Location(0.0, 0.0), {"Burger": Decimal("12.00")}))
        svc.add_courier(Courier("C_far", "Far", Location(5.0, 5.0)))
        svc.add_courier(Courier("C_near", "Near", Location(0.1, 0.1)))

        ord_ = svc.place_order("u1", "R1", [("Burger", 2)])
        c = svc.assign_nearest_courier(ord_.order_id)
        self.assertEqual(c.courier_id, "C_near")
        self.assertFalse(c.available)

        for st in (DeliveryOrderStatus.CONFIRMED, DeliveryOrderStatus.PREPARING, DeliveryOrderStatus.PICKED_UP, DeliveryOrderStatus.DELIVERED):
            svc.advance_status(ord_.order_id, st)
        self.assertTrue(c.available)


if __name__ == "__main__":
    unittest.main()
