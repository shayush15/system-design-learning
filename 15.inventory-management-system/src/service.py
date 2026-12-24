from __future__ import annotations

from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
import threading
from typing import Callable
import uuid

from enums import AlertSeverity, ReservationStatus, StockMovementType
from models import (
    InvalidReservationStateError,
    LowStockEvent,
    Reservation,
    ReservationItem,
    ReservationNotFoundError,
    SKU,
    StockLedgerEntry,
    Warehouse,
    WarehouseStock,
)
from observers import LowStockAlertPublisher
from strategies import AllocationStrategy, SingleWarehouseFirstStrategy


class InventoryService:
    """Thread-safe multi-warehouse inventory service with soft reservations, TTL, CAS, and alerts."""

    def __init__(
        self,
        allocation_strategy: AllocationStrategy | None = None,
        alert_publisher: LowStockAlertPublisher | None = None,
        clock: Callable[[], datetime] | None = None,
        default_ttl_seconds: int = 600,
    ) -> None:
        self._allocation_strategy = allocation_strategy or SingleWarehouseFirstStrategy()
        self._alert_publisher = alert_publisher or LowStockAlertPublisher()
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._default_ttl_seconds = default_ttl_seconds

        self._warehouses: dict[str, Warehouse] = {}
        self._skus: dict[str, SKU] = {}
        self._stocks: dict[tuple[str, str], WarehouseStock] = {}
        self._reservations: dict[str, Reservation] = {}
        self._ledger: list[StockLedgerEntry] = []
        self._ledger_seq = 0

        # Idempotency maps: key -> reservation_id
        self._reserve_idempotency: dict[str, str] = {}
        self._transition_idempotency: dict[str, ReservationStatus] = {}

        self._catalog_lock = threading.RLock()
        self._ledger_lock = threading.Lock()
        self._idem_lock = threading.Lock()

    def register_warehouse(self, warehouse: Warehouse) -> None:
        with self._catalog_lock:
            self._warehouses[warehouse.warehouse_id] = warehouse

    def register_sku(self, sku: SKU) -> None:
        with self._catalog_lock:
            self._skus[sku.sku_id] = sku

    def restock(
        self,
        warehouse_id: str,
        sku_id: str,
        quantity: int,
        reorder_threshold: int = 10,
    ) -> WarehouseStock:
        if warehouse_id not in self._warehouses:
            raise ValueError(f"Unknown warehouse: {warehouse_id}")
        if sku_id not in self._skus:
            raise ValueError(f"Unknown SKU: {sku_id}")

        with self._catalog_lock:
            key = (warehouse_id, sku_id)
            stock = self._stocks.get(key)
            if stock is None:
                stock = WarehouseStock(
                    warehouse_id=warehouse_id,
                    sku_id=sku_id,
                    available=0,
                    reorder_threshold=reorder_threshold,
                )
                self._stocks[key] = stock

        with stock.lock:
            stock.restock(quantity)
            self._append_ledger(
                warehouse_id=warehouse_id,
                sku_id=sku_id,
                movement_type=StockMovementType.RESTOCK,
                delta_available=quantity,
                delta_reserved=0,
                reservation_id=None,
            )
        return stock

    def adjust_stock_optimistic(
        self,
        warehouse_id: str,
        sku_id: str,
        delta: int,
        expected_version: int,
    ) -> WarehouseStock:
        stock = self._get_stock_or_raise(warehouse_id, sku_id)
        events: list[LowStockEvent] = []
        with stock.lock:
            stock.adjust_with_cas(delta, expected_version)
            self._append_ledger(
                warehouse_id=warehouse_id,
                sku_id=sku_id,
                movement_type=StockMovementType.ADJUST,
                delta_available=delta,
                delta_reserved=0,
                reservation_id=None,
            )
            if delta < 0 and stock.available <= stock.reorder_threshold:
                events.append(self._build_low_stock_event(stock))

        self._alert_publisher.notify(events)
        return stock

    def reserve_stock(
        self,
        order_id: str,
        sku_quantities: dict[str, int],
        idempotency_key: str,
        ttl_seconds: int | None = None,
    ) -> Reservation:
        if not sku_quantities:
            raise ValueError("sku_quantities cannot be empty")
        for sku_id, qty in sku_quantities.items():
            if qty <= 0:
                raise ValueError(f"Quantity for {sku_id} must be positive")

        with self._idem_lock:
            existing_res_id = self._reserve_idempotency.get(idempotency_key)
            if existing_res_id is not None:
                return self._reservations[existing_res_id]

        # Collect all candidate stocks for requested SKUs and lock in deterministic order
        with self._catalog_lock:
            candidate_stocks = [
                stock
                for key, stock in sorted(self._stocks.items())
                if key[1] in sku_quantities
            ]

        now = self._clock()
        ttl = ttl_seconds if ttl_seconds is not None else self._default_ttl_seconds
        events: list[LowStockEvent] = []

        with ExitStack() as stack:
            for stock in candidate_stocks:
                stack.enter_context(stock.lock)

            # Re-check idempotency in case a concurrent thread completed while we waited
            with self._idem_lock:
                existing_res_id = self._reserve_idempotency.get(idempotency_key)
                if existing_res_id is not None:
                    return self._reservations[existing_res_id]

            available_by_sku: dict[str, dict[str, int]] = {sku: {} for sku in sku_quantities}
            stock_map: dict[tuple[str, str], WarehouseStock] = {}
            for stock in candidate_stocks:
                available_by_sku[stock.sku_id][stock.warehouse_id] = stock.available
                stock_map[(stock.warehouse_id, stock.sku_id)] = stock

            plan = self._allocation_strategy.allocate(sku_quantities, available_by_sku)

            reservation_id = f"res_{uuid.uuid4().hex[:12]}"
            for item in plan:
                stock = stock_map[(item.warehouse_id, item.sku_id)]
                stock.reserve(item.quantity)
                self._append_ledger(
                    warehouse_id=item.warehouse_id,
                    sku_id=item.sku_id,
                    movement_type=StockMovementType.RESERVE,
                    delta_available=-item.quantity,
                    delta_reserved=item.quantity,
                    reservation_id=reservation_id,
                )
                if stock.available <= stock.reorder_threshold:
                    events.append(self._build_low_stock_event(stock))

            reservation = Reservation(
                reservation_id=reservation_id,
                order_id=order_id,
                idempotency_key=idempotency_key,
                items=tuple(plan),
                status=ReservationStatus.ACTIVE,
                created_at=now,
                expires_at=now + timedelta(seconds=ttl),
                updated_at=now,
            )
            with self._catalog_lock:
                self._reservations[reservation_id] = reservation
            with self._idem_lock:
                self._reserve_idempotency[idempotency_key] = reservation_id

        # Notify observers strictly outside locks
        self._alert_publisher.notify(events)
        return reservation

    def commit_reservation(self, reservation_id: str, idempotency_key: str) -> Reservation:
        reservation = self._get_reservation_or_raise(reservation_id)
        idem_token = f"commit:{reservation_id}:{idempotency_key}"

        with reservation.lock:
            with self._idem_lock:
                if idem_token in self._transition_idempotency:
                    return reservation

            if reservation.status == ReservationStatus.COMMITTED:
                raise InvalidReservationStateError(
                    f"Reservation {reservation_id} is already COMMITTED"
                )
            if reservation.status != ReservationStatus.ACTIVE:
                raise InvalidReservationStateError(
                    f"Cannot commit reservation {reservation_id} in state {reservation.status.value}"
                )

            now = self._clock()
            if now > reservation.expires_at:
                self._expire_locked(reservation, now)
                from models import ReservationExpiredError

                raise ReservationExpiredError(
                    f"Reservation {reservation_id} expired at {reservation.expires_at.isoformat()}"
                )

            stocks = self._lock_sorted_stocks_for_items(reservation.items)
            with ExitStack() as stack:
                for stock in stocks:
                    stack.enter_context(stock.lock)
                for item in reservation.items:
                    stock = self._stocks[(item.warehouse_id, item.sku_id)]
                    stock.commit(item.quantity)
                    self._append_ledger(
                        warehouse_id=item.warehouse_id,
                        sku_id=item.sku_id,
                        movement_type=StockMovementType.COMMIT,
                        delta_available=0,
                        delta_reserved=-item.quantity,
                        reservation_id=reservation_id,
                    )

            reservation.status = ReservationStatus.COMMITTED
            reservation.updated_at = now
            with self._idem_lock:
                self._transition_idempotency[idem_token] = ReservationStatus.COMMITTED
            return reservation

    def release_reservation(self, reservation_id: str, idempotency_key: str) -> Reservation:
        reservation = self._get_reservation_or_raise(reservation_id)
        idem_token = f"release:{reservation_id}:{idempotency_key}"

        with reservation.lock:
            with self._idem_lock:
                if idem_token in self._transition_idempotency:
                    return reservation

            if reservation.status != ReservationStatus.ACTIVE:
                raise InvalidReservationStateError(
                    f"Cannot release reservation {reservation_id} in state {reservation.status.value}"
                )

            now = self._clock()
            stocks = self._lock_sorted_stocks_for_items(reservation.items)
            with ExitStack() as stack:
                for stock in stocks:
                    stack.enter_context(stock.lock)
                for item in reservation.items:
                    stock = self._stocks[(item.warehouse_id, item.sku_id)]
                    stock.release(item.quantity)
                    self._append_ledger(
                        warehouse_id=item.warehouse_id,
                        sku_id=item.sku_id,
                        movement_type=StockMovementType.RELEASE,
                        delta_available=item.quantity,
                        delta_reserved=-item.quantity,
                        reservation_id=reservation_id,
                    )

            reservation.status = ReservationStatus.RELEASED
            reservation.updated_at = now
            with self._idem_lock:
                self._transition_idempotency[idem_token] = ReservationStatus.RELEASED
            return reservation

    def expire_stale_reservations(self) -> int:
        now = self._clock()
        with self._catalog_lock:
            active_candidates = [
                res
                for res in self._reservations.values()
                if res.status == ReservationStatus.ACTIVE and now > res.expires_at
            ]

        expired_count = 0
        for res in active_candidates:
            with res.lock:
                if res.status == ReservationStatus.ACTIVE and now > res.expires_at:
                    self._expire_locked(res, now)
                    expired_count += 1
        return expired_count

    def get_stock(self, warehouse_id: str, sku_id: str) -> WarehouseStock:
        return self._get_stock_or_raise(warehouse_id, sku_id)

    def get_ledger(self, sku_id: str | None = None) -> list[StockLedgerEntry]:
        with self._ledger_lock:
            if sku_id is None:
                return list(self._ledger)
            return [e for e in self._ledger if e.sku_id == sku_id]

    def _expire_locked(self, reservation: Reservation, now: datetime) -> None:
        stocks = self._lock_sorted_stocks_for_items(reservation.items)
        with ExitStack() as stack:
            for stock in stocks:
                stack.enter_context(stock.lock)
            for item in reservation.items:
                stock = self._stocks[(item.warehouse_id, item.sku_id)]
                stock.release(item.quantity)
                self._append_ledger(
                    warehouse_id=item.warehouse_id,
                    sku_id=item.sku_id,
                    movement_type=StockMovementType.EXPIRE,
                    delta_available=item.quantity,
                    delta_reserved=-item.quantity,
                    reservation_id=reservation.reservation_id,
                )
        reservation.status = ReservationStatus.EXPIRED
        reservation.updated_at = now

    def _lock_sorted_stocks_for_items(
        self, items: tuple[ReservationItem, ...]
    ) -> list[WarehouseStock]:
        keys = sorted({(item.warehouse_id, item.sku_id) for item in items})
        return [self._stocks[k] for k in keys]

    def _get_stock_or_raise(self, warehouse_id: str, sku_id: str) -> WarehouseStock:
        with self._catalog_lock:
            stock = self._stocks.get((warehouse_id, sku_id))
        if stock is None:
            raise ValueError(f"No stock record for ({warehouse_id}, {sku_id})")
        return stock

    def _get_reservation_or_raise(self, reservation_id: str) -> Reservation:
        with self._catalog_lock:
            res = self._reservations.get(reservation_id)
        if res is None:
            raise ReservationNotFoundError(f"Reservation not found: {reservation_id}")
        return res

    def _build_low_stock_event(self, stock: WarehouseStock) -> LowStockEvent:
        severity = AlertSeverity.CRITICAL if stock.available == 0 else AlertSeverity.WARNING
        return LowStockEvent(
            warehouse_id=stock.warehouse_id,
            sku_id=stock.sku_id,
            available=stock.available,
            reorder_threshold=stock.reorder_threshold,
            severity=severity,
            occurred_at=self._clock(),
        )

    def _append_ledger(
        self,
        warehouse_id: str,
        sku_id: str,
        movement_type: StockMovementType,
        delta_available: int,
        delta_reserved: int,
        reservation_id: str | None,
    ) -> None:
        with self._ledger_lock:
            self._ledger_seq += 1
            self._ledger.append(
                StockLedgerEntry(
                    ledger_id=self._ledger_seq,
                    warehouse_id=warehouse_id,
                    sku_id=sku_id,
                    movement_type=movement_type,
                    delta_available=delta_available,
                    delta_reserved=delta_reserved,
                    reservation_id=reservation_id,
                    created_at=self._clock(),
                )
            )
