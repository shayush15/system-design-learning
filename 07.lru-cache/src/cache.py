from __future__ import annotations

import threading
from typing import Callable, Dict, Generic, List, Optional, TypeVar

from enums import EvictionReason
from models import (
    CacheEntry,
    CacheStats,
    EvictionEvent,
    SystemTimeProvider,
    TimeProvider,
)

K = TypeVar("K")
V = TypeVar("V")
EvictionCallback = Callable[[EvictionEvent[K, V]], None]


class LRUCache(Generic[K, V]):
    """Thread-safe O(1) LRU Cache with optional TTL and eviction callbacks.

    Uses a HashMap (`dict`) for O(1) key lookup paired with a sentinel-bounded
    Doubly Linked List where `head.next` is MRU and `tail.prev` is LRU.
    """

    def __init__(
        self,
        capacity: int,
        default_ttl_seconds: Optional[float] = None,
        on_evict: Optional[EvictionCallback[K, V]] = None,
        clock: Optional[TimeProvider] = None,
    ) -> None:
        if capacity <= 0:
            raise ValueError(f"capacity must be > 0, got {capacity}")
        if default_ttl_seconds is not None and default_ttl_seconds <= 0:
            raise ValueError("default_ttl_seconds must be > 0 when provided")

        self._capacity = capacity
        self._default_ttl = default_ttl_seconds
        self._on_evict = on_evict
        self._clock: TimeProvider = clock or SystemTimeProvider()
        self._lock = threading.RLock()

        self._entries: Dict[K, CacheEntry[K, V]] = {}
        # Sentinel nodes eliminate null-pointer edge cases on insert/unlink.
        self._head: CacheEntry[K, V] = CacheEntry(None, None)  # type: ignore[arg-type]
        self._tail: CacheEntry[K, V] = CacheEntry(None, None)  # type: ignore[arg-type]
        self._head.next = self._tail
        self._tail.prev = self._head

        self._hits = 0
        self._misses = 0
        self._evictions = 0
        self._expirations = 0

    @property
    def capacity(self) -> int:
        return self._capacity

    def get(self, key: K) -> Optional[V]:
        events: List[EvictionEvent[K, V]] = []
        result: Optional[V] = None

        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                self._misses += 1
                return None

            now = self._clock.now()
            if entry.is_expired(now):
                self._misses += 1
                self._expirations += 1
                events.append(self._remove_entry_locked(entry, EvictionReason.EXPIRED, now))
            else:
                self._hits += 1
                self._move_to_front_locked(entry)
                result = entry.value

        self._emit_events(events)
        return result

    def peek(self, key: K) -> Optional[V]:
        """Inspect value without altering LRU recency order."""
        events: List[EvictionEvent[K, V]] = []
        result: Optional[V] = None

        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return None
            now = self._clock.now()
            if entry.is_expired(now):
                self._expirations += 1
                events.append(self._remove_entry_locked(entry, EvictionReason.EXPIRED, now))
            else:
                result = entry.value

        self._emit_events(events)
        return result

    def put(self, key: K, value: V, ttl_seconds: Optional[float] = None) -> None:
        if ttl_seconds is not None and ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be > 0 when provided")

        events: List[EvictionEvent[K, V]] = []
        with self._lock:
            now = self._clock.now()
            effective_ttl = ttl_seconds if ttl_seconds is not None else self._default_ttl
            expires_at = (now + effective_ttl) if effective_ttl is not None else None

            existing = self._entries.get(key)
            if existing is not None:
                existing.value = value
                existing.expires_at = expires_at
                self._move_to_front_locked(existing)
            else:
                if len(self._entries) >= self._capacity:
                    # Prefer evicting an expired tail if present, otherwise LRU tail.
                    lru_node = self._tail.prev
                    assert lru_node is not None and lru_node is not self._head
                    reason = (
                        EvictionReason.EXPIRED
                        if lru_node.is_expired(now)
                        else EvictionReason.CAPACITY
                    )
                    if reason == EvictionReason.EXPIRED:
                        self._expirations += 1
                    else:
                        self._evictions += 1
                    events.append(self._remove_entry_locked(lru_node, reason, now))

                new_entry = CacheEntry(key=key, value=value, expires_at=expires_at)
                self._entries[key] = new_entry
                self._insert_front_locked(new_entry)

        self._emit_events(events)

    def delete(self, key: K) -> bool:
        event: Optional[EvictionEvent[K, V]] = None
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return False
            event = self._remove_entry_locked(
                entry, EvictionReason.MANUAL_DELETE, self._clock.now()
            )
        self._emit_events([event])
        return True

    def purge_expired(self) -> int:
        """Actively remove all expired entries; returns count removed."""
        events: List[EvictionEvent[K, V]] = []
        with self._lock:
            now = self._clock.now()
            expired_nodes = [
                entry for entry in self._entries.values() if entry.is_expired(now)
            ]
            for node in expired_nodes:
                self._expirations += 1
                events.append(self._remove_entry_locked(node, EvictionReason.EXPIRED, now))

        self._emit_events(events)
        return len(events)

    def clear(self) -> None:
        events: List[EvictionEvent[K, V]] = []
        with self._lock:
            now = self._clock.now()
            for entry in list(self._entries.values()):
                events.append(self._remove_entry_locked(entry, EvictionReason.CLEARED, now))
        self._emit_events(events)

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)

    def stats(self) -> CacheStats:
        with self._lock:
            return CacheStats(
                hits=self._hits,
                misses=self._misses,
                evictions=self._evictions,
                expirations=self._expirations,
                size=len(self._entries),
                capacity=self._capacity,
            )

    # --- Internal DLL helpers (caller must hold self._lock) ---

    def _insert_front_locked(self, node: CacheEntry[K, V]) -> None:
        first = self._head.next
        assert first is not None
        node.prev = self._head
        node.next = first
        self._head.next = node
        first.prev = node

    def _unlink_locked(self, node: CacheEntry[K, V]) -> None:
        prev_node = node.prev
        next_node = node.next
        assert prev_node is not None and next_node is not None
        prev_node.next = next_node
        next_node.prev = prev_node
        node.prev = None
        node.next = None

    def _move_to_front_locked(self, node: CacheEntry[K, V]) -> None:
        self._unlink_locked(node)
        self._insert_front_locked(node)

    def _remove_entry_locked(
        self, node: CacheEntry[K, V], reason: EvictionReason, now: float
    ) -> EvictionEvent[K, V]:
        self._unlink_locked(node)
        del self._entries[node.key]
        return EvictionEvent(
            key=node.key,
            value=node.value,
            reason=reason,
            timestamp=now,
        )

    def _emit_events(self, events: List[EvictionEvent[K, V]]) -> None:
        if self._on_evict is None or not events:
            return
        for event in events:
            self._on_evict(event)


class ShardedLRUCache(Generic[K, V]):
    """Lock-striped LRU Cache partitioned across N independent LRUCache shards.

    Reduces lock contention under heavy multi-threaded reads/writes by N_shards.
    """

    def __init__(
        self,
        total_capacity: int,
        num_shards: int = 16,
        default_ttl_seconds: Optional[float] = None,
        on_evict: Optional[EvictionCallback[K, V]] = None,
        clock: Optional[TimeProvider] = None,
    ) -> None:
        if total_capacity <= 0:
            raise ValueError(f"total_capacity must be > 0, got {total_capacity}")
        if num_shards <= 0:
            raise ValueError(f"num_shards must be > 0, got {num_shards}")

        effective_shards = min(num_shards, total_capacity)
        base_cap, remainder = divmod(total_capacity, effective_shards)

        self._shards: List[LRUCache[K, V]] = []
        for idx in range(effective_shards):
            shard_cap = base_cap + (1 if idx < remainder else 0)
            self._shards.append(
                LRUCache(
                    capacity=shard_cap,
                    default_ttl_seconds=default_ttl_seconds,
                    on_evict=on_evict,
                    clock=clock,
                )
            )

    @property
    def num_shards(self) -> int:
        return len(self._shards)

    def _shard_for(self, key: K) -> LRUCache[K, V]:
        return self._shards[hash(key) % len(self._shards)]

    def get(self, key: K) -> Optional[V]:
        return self._shard_for(key).get(key)

    def peek(self, key: K) -> Optional[V]:
        return self._shard_for(key).peek(key)

    def put(self, key: K, value: V, ttl_seconds: Optional[float] = None) -> None:
        self._shard_for(key).put(key, value, ttl_seconds=ttl_seconds)

    def delete(self, key: K) -> bool:
        return self._shard_for(key).delete(key)

    def purge_expired(self) -> int:
        return sum(shard.purge_expired() for shard in self._shards)

    def clear(self) -> None:
        for shard in self._shards:
            shard.clear()

    def __len__(self) -> int:
        return sum(len(shard) for shard in self._shards)

    def stats(self) -> CacheStats:
        shard_stats = [shard.stats() for shard in self._shards]
        return CacheStats(
            hits=sum(s.hits for s in shard_stats),
            misses=sum(s.misses for s in shard_stats),
            evictions=sum(s.evictions for s in shard_stats),
            expirations=sum(s.expirations for s in shard_stats),
            size=sum(s.size for s in shard_stats),
            capacity=sum(s.capacity for s in shard_stats),
        )
