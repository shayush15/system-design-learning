from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
import threading

from enums import AlertSeverity, ReservationStatus, StockMovementType


class InventoryError(Exception):
    """Base domain error for inventory operations."""


class InsufficientStockError(InventoryError):
    """Raised when requested quantity exceeds available stock."""


class OptimisticLockError(InventoryError):
    """Raised when CAS expected_version does not match current stock version."""


class ReservationNotFoundError(InventoryError):
    """Raised when reservation_id does not exist."""


class ReservationExpiredError(InventoryError):
    """Raised when attempting to commit an expired reservation."""


class InvalidReservationStateError(InventoryError):
    """Raised when transitioning a reservation from a terminal state."""


@dataclass(frozen=True)
class SKU:
    sku_id: str
    name: str
    unit_price: Decimal


@dataclass(frozen=True)
class Warehouse:
    warehouse_id: str
    name: str
    region: str


@dataclass(frozen=True)
class ReservationItem:
    warehouse_id: str
    sku_id: str
    quantity: int


@dataclass(frozen=True)
class LowStockEvent:
    warehouse_id: str
    sku_id: str
    available: int
    reorder_threshold: int
    severity: AlertSeverity
    occurred_at: datetime


@dataclass(frozen=True)
class StockLedgerEntry:
    ledger_id: int
    warehouse_id: str
    sku_id: str
    movement_type: StockMovementType
    delta_available: int
    delta_reserved: int
    reservation_id: str | None
    created_at: datetime


class WarehouseStock:
    """Thread-safe stock bucket for a (warehouse_id, sku_id) pair with CAS version."""

    def __init__(
        self,
        warehouse_id: str,
        sku_id: str,
        available: int = 0,
        reorder_threshold: int = 10,
    ) -> None:
        if available < 0 or reorder_threshold < 0:
            raise ValueError("available and reorder_threshold must be non-negative")
        self.warehouse_id = warehouse_id
        self.sku_id = sku_id
        self.available = available
        self.reserved = 0
        self.reorder_threshold = reorder_threshold
        self.version = 1
        self.lock = threading.RLock()

    @property
    def total_on_hand(self) -> int:
        return self.available + self.reserved

    def restock(self, quantity: int) -> None:
        if quantity <= 0:
            raise ValueError("restock quantity must be positive")
        self.available += quantity
        self.version += 1

    def adjust_with_cas(self, delta: int, expected_version: int) -> None:
        if self.version != expected_version:
            raise OptimisticLockError(
                f"Version mismatch for ({self.warehouse_id}, {self.sku_id}): "
                f"expected {expected_version}, actual {self.version}"
            )
        new_available = self.available + delta
        if new_available < 0:
            raise InsufficientStockError(
                f"Adjustment would make available negative ({new_available}) "
                f"for ({self.warehouse_id}, {self.sku_id})"
            )
        self.available = new_available
        self.version += 1

    def reserve(self, quantity: int) -> None:
        if quantity <= 0:
            raise ValueError("reserve quantity must be positive")
        if self.available < quantity:
            raise InsufficientStockError(
                f"Insufficient stock for ({self.warehouse_id}, {self.sku_id}): "
                f"requested={quantity}, available={self.available}"
            )
        self.available -= quantity
        self.reserved += quantity
        self.version += 1

    def commit(self, quantity: int) -> None:
        if quantity <= 0 or self.reserved < quantity:
            raise InventoryError(
                f"Cannot commit {quantity}; reserved={self.reserved} "
                f"for ({self.warehouse_id}, {self.sku_id})"
            )
        self.reserved -= quantity
        self.version += 1

    def release(self, quantity: int) -> None:
        if quantity <= 0 or self.reserved < quantity:
            raise InventoryError(
                f"Cannot release {quantity}; reserved={self.reserved} "
                f"for ({self.warehouse_id}, {self.sku_id})"
            )
        self.reserved -= quantity
        self.available += quantity
        self.version += 1


@dataclass
class Reservation:
    reservation_id: str
    order_id: str
    idempotency_key: str
    items: tuple[ReservationItem, ...]
    status: ReservationStatus
    created_at: datetime
    expires_at: datetime
    updated_at: datetime
    lock: threading.RLock = field(default_factory=threading.RLock, repr=False, compare=False)
