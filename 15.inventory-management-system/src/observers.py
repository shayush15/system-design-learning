from __future__ import annotations

from typing import Protocol
import threading

from models import LowStockEvent


class InventoryObserver(Protocol):
    def on_low_stock(self, event: LowStockEvent) -> None:
        ...


class LowStockAlertPublisher:
    """Publishes LowStockEvents outside stock locks to avoid lock contention or re-entrancy."""

    def __init__(self) -> None:
        self._observers: list[InventoryObserver] = []
        self._lock = threading.Lock()

    def subscribe(self, observer: InventoryObserver) -> None:
        with self._lock:
            if observer not in self._observers:
                self._observers.append(observer)

    def unsubscribe(self, observer: InventoryObserver) -> None:
        with self._lock:
            if observer in self._observers:
                self._observers.remove(observer)

    def notify(self, events: list[LowStockEvent]) -> None:
        if not events:
            return
        with self._lock:
            snapshot = list(self._observers)
        for event in events:
            for observer in snapshot:
                observer.on_low_stock(event)


class ProcurementAlertObserver:
    """Records low-stock alerts for procurement / webhook dispatch."""

    def __init__(self) -> None:
        self.events: list[LowStockEvent] = []
        self._lock = threading.Lock()

    def on_low_stock(self, event: LowStockEvent) -> None:
        with self._lock:
            self.events.append(event)


class AuditMetricsObserver:
    """Tracks alert counts by severity."""

    def __init__(self) -> None:
        self.counts_by_severity: dict[str, int] = {}
        self._lock = threading.Lock()

    def on_low_stock(self, event: LowStockEvent) -> None:
        with self._lock:
            key = event.severity.value
            self.counts_by_severity[key] = self.counts_by_severity.get(key, 0) + 1
