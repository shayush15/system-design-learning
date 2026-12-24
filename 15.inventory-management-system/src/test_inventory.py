from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from enums import AlertSeverity, ReservationStatus
from models import (
    InsufficientStockError,
    InvalidReservationStateError,
    OptimisticLockError,
    ReservationExpiredError,
    SKU,
    Warehouse,
)
from observers import AuditMetricsObserver, LowStockAlertPublisher, ProcurementAlertObserver
from service import InventoryService
from strategies import SingleWarehouseFirstStrategy


class FakeClock:
    def __init__(self, start: datetime) -> None:
        self.now = start

    def __call__(self) -> datetime:
        return self.now

    def advance(self, seconds: int) -> None:
        self.now += timedelta(seconds=seconds)


class TestInventoryManagementSystem(unittest.TestCase):
    def setUp(self) -> None:
        self.clock = FakeClock(datetime(2026, 1, 15, 12, 0, 0, tzinfo=timezone.utc))
        self.publisher = LowStockAlertPublisher()
        self.alerts = ProcurementAlertObserver()
        self.metrics = AuditMetricsObserver()
        self.publisher.subscribe(self.alerts)
        self.publisher.subscribe(self.metrics)

        self.svc = InventoryService(
            allocation_strategy=SingleWarehouseFirstStrategy(allow_split_fallback=True),
            alert_publisher=self.publisher,
            clock=self.clock,
            default_ttl_seconds=300,
        )
        self.svc.register_warehouse(Warehouse("wh-east", "East", "us-east"))
        self.svc.register_warehouse(Warehouse("wh-west", "West", "us-west"))
        self.svc.register_sku(SKU("SKU-1", "Widget", Decimal("25.00")))
        self.svc.register_sku(SKU("SKU-2", "Gadget", Decimal("50.00")))

    def test_single_warehouse_preferred_and_split_fallback(self) -> None:
        self.svc.restock("wh-east", "SKU-1", 5, reorder_threshold=2)
        self.svc.restock("wh-west", "SKU-1", 4, reorder_threshold=2)
        self.svc.restock("wh-west", "SKU-2", 3, reorder_threshold=1)

        # Single warehouse wh-west can fulfill both SKU-1 (4) and SKU-2 (3)
        res = self.svc.reserve_stock("ord-1", {"SKU-1": 4, "SKU-2": 3}, idempotency_key="k1")
        self.assertTrue(all(item.warehouse_id == "wh-west" for item in res.items))

        # Now wh-west has 0 SKU-1, wh-east has 5 SKU-1; request 3 SKU-1 -> wh-east
        res2 = self.svc.reserve_stock("ord-2", {"SKU-1": 3}, idempotency_key="k2")
        self.assertEqual(res2.items[0].warehouse_id, "wh-east")

    def test_split_warehouse_allocation_across_hubs(self) -> None:
        self.svc.restock("wh-east", "SKU-1", 3)
        self.svc.restock("wh-west", "SKU-1", 3)

        res = self.svc.reserve_stock("ord-split", {"SKU-1": 5}, idempotency_key="k-split")
        total = sum(i.quantity for i in res.items)
        self.assertEqual(total, 5)
        self.assertEqual(len(res.items), 2)

    def test_soft_reserve_commit_and_release_invariants(self) -> None:
        self.svc.restock("wh-east", "SKU-1", 10, reorder_threshold=3)
        res = self.svc.reserve_stock("ord-1", {"SKU-1": 4}, idempotency_key="k1")
        stock = self.svc.get_stock("wh-east", "SKU-1")
        self.assertEqual(stock.available, 6)
        self.assertEqual(stock.reserved, 4)
        self.assertEqual(stock.total_on_hand, 10)

        self.svc.commit_reservation(res.reservation_id, idempotency_key="c1")
        self.assertEqual(res.status, ReservationStatus.COMMITTED)
        self.assertEqual(stock.available, 6)
        self.assertEqual(stock.reserved, 0)
        self.assertEqual(stock.total_on_hand, 6)

        # Cannot release after commit
        with self.assertRaises(InvalidReservationStateError):
            self.svc.release_reservation(res.reservation_id, idempotency_key="r1")

    def test_release_returns_stock_to_available(self) -> None:
        self.svc.restock("wh-east", "SKU-1", 10)
        res = self.svc.reserve_stock("ord-1", {"SKU-1": 4}, idempotency_key="k1")
        self.svc.release_reservation(res.reservation_id, idempotency_key="r1")
        stock = self.svc.get_stock("wh-east", "SKU-1")
        self.assertEqual(stock.available, 10)
        self.assertEqual(stock.reserved, 0)
        self.assertEqual(res.status, ReservationStatus.RELEASED)

    def test_ttl_expiration_reclaims_stock_and_blocks_late_commit(self) -> None:
        self.svc.restock("wh-east", "SKU-1", 5)
        res = self.svc.reserve_stock("ord-ttl", {"SKU-1": 3}, idempotency_key="k-ttl", ttl_seconds=60)
        self.clock.advance(61)

        # Lazy expiration on late commit
        with self.assertRaises(ReservationExpiredError):
            self.svc.commit_reservation(res.reservation_id, idempotency_key="c-late")

        self.assertEqual(res.status, ReservationStatus.EXPIRED)
        stock = self.svc.get_stock("wh-east", "SKU-1")
        self.assertEqual(stock.available, 5)
        self.assertEqual(stock.reserved, 0)

    def test_reaper_expires_stale_reservations(self) -> None:
        self.svc.restock("wh-east", "SKU-1", 5)
        res = self.svc.reserve_stock("ord-ttl", {"SKU-1": 5}, idempotency_key="k-ttl", ttl_seconds=30)
        self.clock.advance(31)
        expired_count = self.svc.expire_stale_reservations()
        self.assertEqual(expired_count, 1)
        self.assertEqual(res.status, ReservationStatus.EXPIRED)
        self.assertEqual(self.svc.get_stock("wh-east", "SKU-1").available, 5)

    def test_idempotency_prevents_double_deduction(self) -> None:
        self.svc.restock("wh-east", "SKU-1", 10)
        r1 = self.svc.reserve_stock("ord-1", {"SKU-1": 3}, idempotency_key="same-key")
        r2 = self.svc.reserve_stock("ord-1", {"SKU-1": 3}, idempotency_key="same-key")
        self.assertEqual(r1.reservation_id, r2.reservation_id)
        self.assertEqual(self.svc.get_stock("wh-east", "SKU-1").available, 7)

        self.svc.commit_reservation(r1.reservation_id, idempotency_key="commit-key")
        self.svc.commit_reservation(r1.reservation_id, idempotency_key="commit-key")
        self.assertEqual(self.svc.get_stock("wh-east", "SKU-1").reserved, 0)

    def test_optimistic_cas_conflict(self) -> None:
        stock = self.svc.restock("wh-east", "SKU-1", 10)
        stale_version = stock.version
        self.svc.reserve_stock("ord-1", {"SKU-1": 2}, idempotency_key="k1")

        with self.assertRaises(OptimisticLockError):
            self.svc.adjust_stock_optimistic("wh-east", "SKU-1", -1, expected_version=stale_version)

        # Using current version succeeds
        updated = self.svc.adjust_stock_optimistic("wh-east", "SKU-1", 5, expected_version=stock.version)
        self.assertEqual(updated.available, 13)

    def test_low_stock_observer_triggered_on_threshold_breach(self) -> None:
        self.svc.restock("wh-east", "SKU-1", 5, reorder_threshold=2)
        self.svc.reserve_stock("ord-1", {"SKU-1": 3}, idempotency_key="k1")
        self.assertEqual(len(self.alerts.events), 1)
        self.assertEqual(self.alerts.events[0].severity, AlertSeverity.WARNING)

        self.svc.reserve_stock("ord-2", {"SKU-1": 2}, idempotency_key="k2")
        self.assertEqual(len(self.alerts.events), 2)
        self.assertEqual(self.alerts.events[1].severity, AlertSeverity.CRITICAL)

    def test_concurrent_reservations_never_oversell(self) -> None:
        self.svc.restock("wh-east", "SKU-1", 5, reorder_threshold=1)
        successes = 0
        failures = 0

        def worker(i: int) -> bool:
            try:
                self.svc.reserve_stock(f"ord-{i}", {"SKU-1": 1}, idempotency_key=f"idem-{i}")
                return True
            except InsufficientStockError:
                return False

        with ThreadPoolExecutor(max_workers=12) as pool:
            for ok in pool.map(worker, range(25)):
                if ok:
                    successes += 1
                else:
                    failures += 1

        self.assertEqual(successes, 5)
        self.assertEqual(failures, 20)
        stock = self.svc.get_stock("wh-east", "SKU-1")
        self.assertEqual(stock.available, 0)
        self.assertEqual(stock.reserved, 5)
        self.assertEqual(stock.total_on_hand, 5)


if __name__ == "__main__":
    unittest.main()
