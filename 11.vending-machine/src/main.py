from decimal import Decimal

from change_maker import CashBox
from enums import Denomination, InsufficientChangeError
from inventory import InventoryManager
from models import Product
from vending_service import VendingMachine


def main() -> None:
    inv = InventoryManager()
    inv.add_rack("A1", Product("P1", "Sparkling Water", Decimal("35")), quantity=1)
    inv.add_rack("B1", Product("P2", "Protein Bar", Decimal("25")), quantity=1)

    cash_box = CashBox(
        {
            Denomination.TEN: 2,
            Denomination.FIVE: 2,
            Denomination.ONE: 5,
        }
    )
    vm = VendingMachine(inv, cash_box)
    print(f"[1] Initial state: {vm.state.value}, CashBox: {cash_box.total_cash()}")

    vm.insert_money(Denomination.FIFTY)
    receipt = vm.select_product("A1")
    print(
        f"[2] Purchased {receipt.product.name} | Change: {receipt.change_amount} "
        f"({ {k.value: v for k, v in receipt.change_breakdown.items()} })"
    )
    print(f"[3] Machine state: {vm.state.value}, Stock: {inv.snapshot()}")

    # Simulate insufficient change rollback (insert 100 for 25 item when box lacks 75)
    vm.insert_money(Denomination.HUNDRED)
    try:
        vm.select_product("B1")
    except InsufficientChangeError as exc:
        print(f"[4] Rollback triggered: {exc} | State: {vm.state.value}, Inserted: {vm.inserted_amount}")

    # Exact payment for last item -> transitions to OUT_OF_STOCK
    vm.insert_money(Denomination.TWENTY)
    vm.insert_money(Denomination.FIVE)
    receipt2 = vm.select_product("B1")
    print(f"[5] Purchased last item {receipt2.product.name} | State: {vm.state.value}")

    # Restock recovers machine to IDLE
    vm.restock("A1", 5)
    print(f"[6] Restocked A1 -> State: {vm.state.value}, Stock: {inv.snapshot()}")


if __name__ == "__main__":
    main()
