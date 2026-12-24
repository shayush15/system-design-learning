from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Generic, Optional, Protocol, TypeVar

from enums import EvictionReason

K = TypeVar("K")
V = TypeVar("V")


class TimeProvider(Protocol):
    """Abstraction over monotonic time for deterministic TTL testing."""

    def now(self) -> float: ...


class SystemTimeProvider:
    """Production monotonic clock."""

    def now(self) -> float:
        return time.monotonic()


class FakeTimeProvider:
    """Thread-safe controllable monotonic clock for unit tests and simulations."""

    def __init__(self, initial: float = 0.0) -> None:
        self._now = initial
        self._lock = threading.Lock()

    def now(self) -> float:
        with self._lock:
            return self._now

    def advance(self, seconds: float) -> float:
        if seconds < 0:
            raise ValueError("Cannot advance clock backwards")
        with self._lock:
            self._now += seconds
            return self._now


class CacheEntry(Generic[K, V]):
    """Doubly linked list node stored inside LRUCache."""

    __slots__ = ("key", "value", "expires_at", "prev", "next")

    def __init__(
        self,
        key: K,
        value: V,
        expires_at: Optional[float] = None,
    ) -> None:
        self.key: K = key
        self.value: V = value
        self.expires_at: Optional[float] = expires_at
        self.prev: Optional[CacheEntry[K, V]] = None
        self.next: Optional[CacheEntry[K, V]] = None

    def is_expired(self, current_time: float) -> bool:
        return self.expires_at is not None and current_time >= self.expires_at


@dataclass(frozen=True)
class EvictionEvent(Generic[K, V]):
    """Immutable event emitted whenever a cache entry is evicted or deleted."""

    key: K
    value: V
    reason: EvictionReason
    timestamp: float


@dataclass(frozen=True)
class CacheStats:
    """Point-in-time snapshot of cache performance counters."""

    hits: int
    misses: int
    evictions: int
    expirations: int
    size: int
    capacity: int

    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return (self.hits / total) if total > 0 else 0.0
