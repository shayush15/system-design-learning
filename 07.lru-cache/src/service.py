from __future__ import annotations

import threading
from typing import Callable, Dict, Generic, Optional, Protocol, TypeVar

K = TypeVar("K")
V = TypeVar("V")

_NEGATIVE_SENTINEL = object()


class CacheBackend(Protocol[K, V]):
    def get(self, key: K) -> Optional[V]: ...
    def put(self, key: K, value: V, ttl_seconds: Optional[float] = None) -> None: ...
    def delete(self, key: K) -> bool: ...


class _InFlightCall(Generic[V]):
    """Coordinates concurrent callers waiting on a single origin load."""

    def __init__(self) -> None:
        self.event = threading.Event()
        self.value: Optional[V] = None
        self.error: Optional[BaseException] = None


class CacheAsideService(Generic[K, V]):
    """Cache-aside orchestrator with Singleflight stampede protection.

    When N threads miss the same key simultaneously, only 1 thread invokes
    `loader(key)` while the remaining N-1 threads await its result.
    """

    def __init__(
        self,
        cache: CacheBackend[K, object],
        loader: Callable[[K], Optional[V]],
        negative_ttl_seconds: Optional[float] = 30.0,
    ) -> None:
        self._cache = cache
        self._loader = loader
        self._negative_ttl_seconds = negative_ttl_seconds
        self._flight_lock = threading.Lock()
        self._in_flight: Dict[K, _InFlightCall[Optional[V]]] = {}
        self.origin_calls = 0
        self.coalesced_waiters = 0

    def get_or_load(
        self, key: K, ttl_seconds: Optional[float] = None
    ) -> Optional[V]:
        cached = self._cache.get(key)
        if cached is _NEGATIVE_SENTINEL:
            return None
        if cached is not None:
            return cached  # type: ignore[return-value]

        with self._flight_lock:
            # Double-check cache inside lock in case a loader just finished.
            cached = self._cache.get(key)
            if cached is _NEGATIVE_SENTINEL:
                return None
            if cached is not None:
                return cached  # type: ignore[return-value]

            existing_call = self._in_flight.get(key)
            if existing_call is not None:
                self.coalesced_waiters += 1
                is_leader = False
                call = existing_call
            else:
                call = _InFlightCall()
                self._in_flight[key] = call
                is_leader = True

        if not is_leader:
            call.event.wait()
            if call.error is not None:
                raise call.error
            return call.value

        try:
            self.origin_calls += 1
            loaded = self._loader(key)
            if loaded is None:
                if self._negative_ttl_seconds is not None:
                    self._cache.put(
                        key, _NEGATIVE_SENTINEL, ttl_seconds=self._negative_ttl_seconds
                    )
            else:
                self._cache.put(key, loaded, ttl_seconds=ttl_seconds)
            call.value = loaded
            return loaded
        except BaseException as exc:
            call.error = exc
            raise
        finally:
            with self._flight_lock:
                self._in_flight.pop(key, None)
            call.event.set()

    def invalidate(self, key: K) -> bool:
        return self._cache.delete(key)
