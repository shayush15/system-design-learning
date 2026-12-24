from datetime import datetime, timedelta, timezone
from decimal import Decimal
from billing import SplitEvenlyBillingStrategy
from enums import MenuCategory, OrderStatus
from models import MenuItem, Table
from observers import KitchenDisplaySystem
from service import RestaurantService


def run_demo() -> None:
    print("=== Restaurant Management System Simulation ===")
    svc = RestaurantService()
    kds = KitchenDisplaySystem(verbose=True)
    svc.add_observer(kds)
    svc.add_table(Table("T1", capacity=4))
    svc.add_menu_item(MenuItem("M1", "Margherita Pizza", Decimal("14.00"), MenuCategory.MAIN))
    svc.add_menu_item(MenuItem("M2", "Lemonade", Decimal("4.00"), MenuCategory.BEVERAGE))

    start = datetime.now(timezone.utc) + timedelta(hours=1)
    res = svc.reserve_table("T1", "Alice", 3, start, start + timedelta(hours=2))
    print(f"Reserved T1: {res.reservation_id}")

    order = svc.place_order("T1", [("M1", 2), ("M2", 3)])
    for st in (OrderStatus.PREPARING, OrderStatus.READY, OrderStatus.SERVED):
        svc.advance_order(order.order_id, st)

    splitter = SplitEvenlyBillingStrategy(diners=3)
    shares = splitter.calculate_per_person(order, tip_percent=Decimal("15"))
    total = svc.settle_bill(order.order_id, splitter, tip_percent=Decimal("15"))
    print(f"Total paid: ${total} | Split 3 ways: {[str(s) for s in shares]}")


if __name__ == "__main__":
    run_demo()
