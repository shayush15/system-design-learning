# 07. LRU Cache (Local & Distributed)

High-Level Design (HLD), Low-Level Design (LLD), and runnable, thread-safe Python code for an **O(1) LRU Cache** with **Doubly Linked List + HashMap**, **TTL expiration**, **sharded lock striping**, **eviction callbacks**, and **Singleflight stampede protection**.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (capacity math, L1+L2 distributed cache architecture, cache stampede/penetration/avalanche deep dives, hot keys & consistent hashing, React TanStack Query/SWR caching UX)
- [`lld.md`](lld.md) — Senior LLD guide (45-min interview flow, UML diagram, sentinel DLL + HashMap invariants, sharded lock striping, outside-lock eviction callbacks, concurrency edge cases)
- `src/` — Runnable, dependency-free Python 3.10+ implementation + unit/concurrency tests:
  - [`enums.py`](src/enums.py) — `EvictionReason` (`CAPACITY`, `EXPIRED`, `MANUAL_DELETE`, `CLEARED`)
  - [`models.py`](src/models.py) — `CacheEntry`, `EvictionEvent`, `CacheStats`, `TimeProvider` (`SystemTimeProvider`, `FakeTimeProvider`)
  - [`cache.py`](src/cache.py) — `LRUCache[K, V]` (O(1) HashMap + Sentinel DLL, TTL, `RLock`) and `ShardedLRUCache[K, V]` (lock striping)
  - [`service.py`](src/service.py) — `CacheAsideService` with **Singleflight** request coalescing & optional negative caching
  - [`main.py`](src/main.py) — End-to-end simulation (eviction, TTL expiration, sharded cache, concurrent stampede protection)
  - [`test_lru_cache.py`](src/test_lru_cache.py) — `unittest` suite covering O(1) order, TTL, callbacks, sharding, singleflight, and `ThreadPoolExecutor` concurrency

## Run Locally
```bash
cd "07.lru-cache/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
