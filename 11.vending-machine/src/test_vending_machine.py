import os
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

sys.path.insert(0, os.path.dirname(__file__))

from change_maker import CashBox
from enums import (
    Denomination,
    InsufficientChangeError,
    InsufficientFundsError,
    InvalidStateError,
    MachineStateType,
    OutOfStockError,
)
from inventory import InventoryManager
from models import Product
from vending_service import VendingMachine


class TestVendingMachine(unittest.TestCase):
    def setUp(self) -> None:
        self.inv = InventoryManager()
        self.inv.add_rack("A1", Product("P1", "Soda", Decimal("35")), quantity=2)
        self.inv.add_rack("B1", Product("P2", "Chips", Decimal("20")), quantity=1)
        self.cash_box = CashBox(
            {
                Denomination.TEN: 2,
                Denomination.FIVE: 2,
                Denomination.ONE: 5,
            }
        )
        self.vm = VendingMachine(self.inv, self.cash_box)

    def test_purchase_with_exact_change(self) -> None:
        self.vm.insert_money(Denomination.FIFTY)
        receipt = self.vm.select_product("A1")
        self.assertEqual(receipt.change_amount, Decimal("15"))
        self.assertEqual(
            receipt.change_breakdown, {Denomination.TEN: 1, Denomination.FIVE: 1}
        )
        self.assertEqual(self.inv.get_rack("A1").quantity, 1)
        self.assertEqual(self.vm.state, MachineStateType.IDLE)

    def test_insufficient_funds_keeps_money_for_more_coins(self) -> None:
        self.vm.insert_money(Denomination.TWENTY)
        with self.assertRaises(InsufficientFundsError):
            self.vm.select_product("A1")
        self.assertEqual(self.vm.state, MachineStateType.HAS_MONEY)
        self.vm.insert_money(Denomination.TWENTY)
        receipt = self.vm.select_product("A1")
        self.assertEqual(receipt.change_amount, Decimal("5"))

    def test_insufficient_change_rolls_back_and_refunds(self) -> None:
        empty_box = CashBox({})
        vm = VendingMachine(self.inv, empty_box)
        initial_qty = self.inv.get_rack("A1").quantity

        vm.insert_money(Denomination.FIFTY)
        with self.assertRaises(InsufficientChangeError):
            vm.select_product("A1")

        self.assertEqual(self.inv.get_rack("A1").quantity, initial_qty)
        self.assertEqual(vm.inserted_amount, Decimal("0"))
        self.assertEqual(vm.state, MachineStateType.IDLE)
        self.assertEqual(empty_box.total_cash(), Decimal("0"))

    def test_cancel_and_refund(self) -> None:
        self.vm.insert_money(Denomination.TWENTY)
        self.vm.insert_money(Denomination.FIVE)
        refund = self.vm.cancel_and_refund()
        self.assertEqual(refund, {Denomination.TWENTY: 1, Denomination.FIVE: 1})
        self.assertEqual(self.vm.state, MachineStateType.IDLE)

    def test_last_item_transitions_to_out_of_stock_and_restock_recovers(self) -> None:
        # Buy A1 twice and B1 once
        for rack, denom in [("A1", Denomination.FIFTY), ("A1", Denomination.FIFTY), ("B1", Denomination.TWENTY)]:
            self.vm.insert_money(denom)
            self.vm.select_product(rack)

        self.assertEqual(self.vm.state, MachineStateType.OUT_OF_STOCK)
        with self.assertRaises(InvalidStateError):
            self.vm.insert_money(Denomination.TEN)

        self.vm.restock("A1", 3)
        self.assertEqual(self.vm.state, MachineStateType.IDLE)

    def test_concurrent_purchases_on_limited_stock(self) -> None:
        inv = InventoryManager()
        inv.add_rack("A1", Product("P1", "Water", Decimal("10")), quantity=3, capacity=10)
        vm = VendingMachine(inv, CashBox({}))

        def buy_one(_: int) -> bool:
            try:
                vm.insert_money(Denomination.TEN)
                vm.select_product("A1")
                return True
            except (OutOfStockError, InvalidStateError, InsufficientFundsError):
                return False

        # Serialize with external barrier? Even without, lock ensures no negative stock
        with ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(buy_one, range(6)))

        self.assertGreaterEqual(inv.get_rack("A1").quantity, 0)


if __name__ == "__main__":
    unittest.main()
