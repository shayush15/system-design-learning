from __future__ import annotations

from typing import Protocol
import threading

from models import NotificationEvent


class LibraryObserver(Protocol):
    def on_event(self, event: NotificationEvent) -> None:
        ...


class LibraryEventPublisher:
    """Dispatches member notification events strictly outside circulation locks."""

    def __init__(self) -> None:
        self._observers: list[LibraryObserver] = []
        self._lock = threading.Lock()

    def subscribe(self, observer: LibraryObserver) -> None:
        with self._lock:
            if observer not in self._observers:
                self._observers.append(observer)

    def notify(self, events: list[NotificationEvent]) -> None:
        if not events:
            return
        with self._lock:
            snapshot = list(self._observers)
        for event in events:
            for observer in snapshot:
                observer.on_event(event)


class MemberNotificationObserver:
    def __init__(self) -> None:
        self.notifications: list[NotificationEvent] = []
        self._lock = threading.Lock()

    def on_event(self, event: NotificationEvent) -> None:
        with self._lock:
            self.notifications.append(event)
