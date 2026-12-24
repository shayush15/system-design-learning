from decimal import Decimal
from enums import DeliveryOrderStatus
from models import Courier, Location, Restaurant
from service import FoodDeliveryService


def run_demo() -> None:
    print("=== Food Delivery Simulation ===")
    svc = FoodDeliveryService()
    svc.add_restaurant(Restaurant("R1", "Taco Hub", Location(10.0, 10.0), {"Taco": Decimal("5.00")}))
    svc.add_courier(Courier("C1", "Sam", Location(10.2, 10.1)))
    order = svc.place_order("cust_1", "R1", [("Taco", 3)])
    courier = svc.assign_nearest_courier(order.order_id)
    for st in (DeliveryOrderStatus.CONFIRMED, DeliveryOrderStatus.PREPARING, DeliveryOrderStatus.PICKED_UP, DeliveryOrderStatus.DELIVERED):
        svc.advance_status(order.order_id, st)
    print(f"Order {order.order_id} delivered by {courier.name} | Total: ${order.total}")


if __name__ == "__main__":
    run_demo()
