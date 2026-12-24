import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from typing import List

from cache import LRUCache, ShardedLRUCache
from enums import EvictionReason
from models import EvictionEvent, FakeTimeProvider
from service import CacheAsideService


class TestLRUCache(unittest.TestCase):
    def test_invalid_capacity_and_ttl_raise(self) -> None:
        with self.assertRaises(ValueError):
            LRUCache(capacity=0)
        with self.assertRaises(ValueError):
            LRUCache(capacity=2, default_ttl_seconds=-1)
        cache: LRUCache[str, int] = LRUCache(capacity=2)
        with self.assertRaises(ValueError):
            cache.put("a", 1, ttl_seconds=0)

    def test_lru_eviction_order_and_update(self) -> None:
        events: List[EvictionEvent[str, int]] = []
        cache: LRUCache[str, int] = LRUCache(capacity=2, on_evict=events.append)

        cache.put("a", 1)
        cache.put("b", 2)
        # Access 'a' -> 'b' is now LRU
        self.assertEqual(cache.get("a"), 1)
        # Update 'a' in place -> still capacity 2, 'b' still LRU
        cache.put("a", 10)
        self.assertEqual(len(cache), 2)

        # Insert 'c' -> evicts 'b'
        cache.put("c", 3)
        self.assertIsNone(cache.get("b"))
        self.assertEqual(cache.get("a"), 10)
        self.assertEqual(cache.get("c"), 3)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].key, "b")
        self.assertEqual(events[0].reason, EvictionReason.CAPACITY)

    def test_capacity_one(self) -> None:
        cache: LRUCache[str, str] = LRUCache(capacity=1)
        cache.put("k1", "v1")
        cache.put("k2", "v2")
        self.assertIsNone(cache.get("k1"))
        self.assertEqual(cache.get("k2"), "v2")
        self.assertEqual(len(cache), 1)

    def test_ttl_lazy_expiration_and_purge(self) -> None:
        clock = FakeTimeProvider(initial=10.0)
        events: List[EvictionEvent[str, str]] = []
        cache: LRUCache[str, str] = LRUCache(
            capacity=4, default_ttl_seconds=5.0, on_evict=events.append, clock=clock
        )
        cache.put("short", "val1")
        cache.put("long", "val2", ttl_seconds=20.0)

        clock.advance(5.0)
        # 'short' expired at t=15.0; 'long' still valid
        self.assertIsNone(cache.get("short"))
        self.assertEqual(cache.get("long"), "val2")
        self.assertEqual(events[-1].reason, EvictionReason.EXPIRED)

        clock.advance(16.0)
        purged = cache.purge_expired()
        self.assertEqual(purged, 1)
        self.assertEqual(len(cache), 0)

    def test_callback_can_reenter_cache_without_deadlock(self) -> None:
        observed_len: List[int] = []

        def callback(event: EvictionEvent[str, int]) -> None:
            observed_len.append(len(reentrant_cache))

        reentrant_cache: LRUCache[str, int] = LRUCache(capacity=1, on_evict=callback)
        reentrant_cache.put("a", 1)
        reentrant_cache.put("b", 2)
        self.assertEqual(observed_len, [1])

    def test_delete_and_clear(self) -> None:
        events: List[EvictionEvent[str, int]] = []
        cache: LRUCache[str, int] = LRUCache(capacity=3, on_evict=events.append)
        cache.put("a", 1)
        cache.put("b", 2)
        self.assertTrue(cache.delete("a"))
        self.assertFalse(cache.delete("missing"))
        self.assertEqual(events[-1].reason, EvictionReason.MANUAL_DELETE)

        cache.clear()
        self.assertEqual(len(cache), 0)
        self.assertEqual(events[-1].reason, EvictionReason.CLEARED)


class TestShardedAndSingleflight(unittest.TestCase):
    def test_sharded_lru_concurrent_stress(self) -> None:
        sharded: ShardedLRUCache[int, int] = ShardedLRUCache(
            total_capacity=200, num_shards=8
        )

        def worker(tid: int) -> None:
            for i in range(100):
                key = (tid * 31 + i) % 150
                sharded.put(key, i)
                _ = sharded.get(key)

        with ThreadPoolExecutor(max_workers=12) as pool:
            list(pool.map(worker, range(12)))

        stats = sharded.stats()
        self.assertLessEqual(stats.size, 200)
        self.assertGreater(stats.hits, 0)

    def test_singleflight_coalesces_concurrent_misses(self) -> None:
        cache: ShardedLRUCache[str, object] = ShardedLRUCache(total_capacity=32, num_shards=4)
        call_count = 0
        count_lock = threading.Lock()

        def loader(key: str) -> str:
            nonlocal call_count
            with count_lock:
                call_count += 1
            time.sleep(0.03)
            return f"loaded:{key}"

        service = CacheAsideService(cache=cache, loader=loader)

        with ThreadPoolExecutor(max_workers=16) as pool:
            results = list(pool.map(lambda _: service.get_or_load("same-key"), range(16)))

        self.assertEqual(results, ["loaded:same-key"] * 16)
        self.assertEqual(call_count, 1)
        self.assertEqual(service.coalesced_waiters, 15)

    def test_negative_caching_prevents_penetration(self) -> None:
        clock = FakeTimeProvider(initial=0.0)
        cache: LRUCache[str, object] = LRUCache(capacity=16, clock=clock)
        calls = 0

        def loader(key: str) -> None:
            nonlocal calls
            calls += 1
            return None

        service = CacheAsideService(cache=cache, loader=loader, negative_ttl_seconds=10.0)
        self.assertIsNone(service.get_or_load("missing"))
        self.assertIsNone(service.get_or_load("missing"))
        self.assertEqual(calls, 1)

        clock.advance(11.0)
        self.assertIsNone(service.get_or_load("missing"))
        self.assertEqual(calls, 2)


if __name__ == "__main__":
    unittest.main()
