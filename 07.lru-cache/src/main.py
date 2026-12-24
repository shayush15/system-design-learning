from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from typing import List

from cache import LRUCache, ShardedLRUCache
from models import EvictionEvent, FakeTimeProvider
from service import CacheAsideService


def run_demo() -> None:
    print("=== 1. Basic O(1) LRU Eviction & Callback ===")
    events: List[EvictionEvent[str, str]] = []
    clock = FakeTimeProvider(initial=100.0)
    cache: LRUCache[str, str] = LRUCache(
        capacity=2,
        default_ttl_seconds=10.0,
        on_evict=events.append,
        clock=clock,
    )
    cache.put("a", "alpha")
    cache.put("b", "beta")
    _ = cache.get("a")  # Promotes 'a' to MRU; 'b' becomes LRU
    cache.put("c", "gamma")  # Evicts 'b' due to CAPACITY
    print(f"get('a')={cache.get('a')}, get('b')={cache.get('b')}, get('c')={cache.get('c')}")
    print(f"Eviction event: {events[-1]}")

    print("\n=== 2. Deterministic TTL Expiration ===")
    clock.advance(11.0)
    print(f"After +11s, get('a')={cache.get('a')} (expired)")
    print(f"Stats: {cache.stats()}")

    print("\n=== 3. ShardedLRUCache + Singleflight Stampede Protection ===")
    sharded: ShardedLRUCache[str, object] = ShardedLRUCache(total_capacity=64, num_shards=8)

    def slow_db_load(key: str) -> str:
        time.sleep(0.05)
        return f"db_payload_for_{key}"

    service = CacheAsideService(cache=sharded, loader=slow_db_load)

    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: service.get_or_load("hot:user:42"), range(16)))

    print(f"16 concurrent misses -> origin_calls={service.origin_calls}, "
          f"coalesced_waiters={service.coalesced_waiters}, sample={results[0]}")
    print(f"Sharded stats: {sharded.stats()}")


if __name__ == "__main__":
    run_demo()
