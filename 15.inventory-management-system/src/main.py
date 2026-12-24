from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from models import InsufficientStockError, SKU, Warehouse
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


def run_demo() -> None:
    clock = FakeClock(datetime(2026, 1, 15, 12, 0, 0, tzinfo=timezone.utc))
    publisher = LowStockAlertPublisher()
    procurement = ProcurementAlertObserver()
    metrics = AuditMetricsObserver()
    publisher.subscribe(procurement)
    publisher.subscribe(metrics)

    svc = InventoryService(
        allocation_strategy=SingleWarehouseFirstStrategy(allow_split_fallback=True),
        alert_publisher=publisher,
        clock=clock,
        default_ttl_seconds=300,
    )

    svc.register_warehouse(Warehouse("wh-east", "US East Hub", "us-east"))
    svc.register_warehouse(Warehouse("wh-west", "US West Hub", "us-west"))
    svc.register_sku(SKU("SKU-LAPTOP", "Pro Laptop 14", Decimal("1499.00")))
    svc.register_sku(SKU("SKU-MOUSE", "Ergonomic Mouse", Decimal("79.99")))

    svc.restock("wh-east", "SKU-LAPTOP", 5, reorder_threshold=3)
    svc.restock("wh-west", "SKU-LAPTOP", 4, reorder_threshold=2)
    svc.restock("wh-east", "SKU-MOUSE", 10, reorder_threshold=4)

    print("1. Soft Reserve (Single Warehouse Preferred):")
    res1 = svc.reserve_stock("ord-1001", {"SKU-LAPTOP": 3, "SKU-MOUSE": 2}, idempotency_key="idem-1")
    print(f"   Reserved {res1.reservation_id}: {res1.items}")
    print(f"   Procurement alerts triggered: {len(procurement.events)}")

    print("2. Idempotent Retry on Commit:")
    svc.commit_reservation(res1.reservation_id, idempotency_key="commit-1")
    svc.commit_reservation(res1.reservation_id, idempotency_key="commit-1")
    east_laptop = svc.get_stock("wh-east", "SKU-LAPTOP")
    print(f"   wh-east SKU-LAPTOP -> available={east_laptop.available}, reserved={east_laptop.reserved}")

    print("3. Soft Reserve + TTL Expiration:")
    res2 = svc.reserve_stock("ord-1002", {"SKU-LAPTOP": 2}, idempotency_key="idem-2", ttl_seconds=60)
    print(f"   Reserved {res2.reservation_id}, advancing clock by 61s...")
    clock.advance(61)
    expired = svc.expire_stale_reservations()
    print(f"   Expired count={expired}, status={res2.status.value}")

    print("4. Concurrent Flash-Sale Oversell Test (20 threads for 6 remaining laptops):")
    results = {"ok": 0, "fail": 0}

    def attempt(idx: int) -> str:
        try:
            svc.reserve_stock(f"flash-{idx}", {"SKU-LAPTOP": 1}, idempotency_key=f"flash-idem-{idx}")
            return "ok"
        except InsufficientStockError:
            return "fail"

    with ThreadPoolExecutor(max_workers=10) as pool:
        for outcome in pool.map(attempt, range(20)):
            results[outcome] += 1

    print(f"   Results: {results} (expected ok=6, fail=14)")
    print(f"   Metrics by severity: {metrics.counts_by_severity}")


if __name__ == "__main__":
    run_demo()
