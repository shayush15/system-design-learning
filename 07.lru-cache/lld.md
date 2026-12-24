# 07. LRU Cache — Low-Level Design (LLD)

## 1. 45-Minute LLD Interview Flow

1. **Minutes 0–5 (Scope & API):** Clarify `get(key)`, `put(key, value, ttl=None)`, `delete(key)`, `capacity`, thread-safety, and eviction/TTL semantics. Confirm O(1) time for `get` and `put`.
2. **Minutes 5–12 (Data Structures):** Explain why **HashMap + Doubly Linked List (DLL)** with **sentinel `head` and `tail` nodes** gives O(1) lookup, O(1) move-to-front, and O(1) tail eviction without null-pointer branches.
3. **Minutes 12–25 (Core Implementation):** Code `CacheEntry`, `_unlink`, `_insert_front`, `get`, `put`, TTL lazy expiration, and eviction callbacks.
4. **Minutes 25–35 (Concurrency & Scaling):** Add `threading.RLock`, explain **Sharded Lock Striping (`ShardedLRUCache`)** to eliminate single-lock contention, and **Singleflight** in `CacheAsideService`.
5. **Minutes 35–45 (Edge Cases & Tests):** Walk through `capacity=1`, expired read eviction, negative TTL validation, outside-lock callback invocation (deadlock avoidance), and deterministic time injection (`TimeProvider`).

---

## 2. Core Entities, Enums & Invariants

### Entities & Value Objects
- **`EvictionReason` (Enum):** `CAPACITY`, `EXPIRED`, `MANUAL_DELETE`, `CLEARED`.
- **`CacheEntry[K, V]`:** Internal DLL node holding `key`, `value`, `expires_at: float | None`, `prev`, `next`.
- **`EvictionEvent[K, V]` (Frozen Dataclass):** Immutable payload emitted to eviction listeners (`key`, `value`, `reason`, `timestamp`).
- **`CacheStats` (Frozen Dataclass):** Snapshot of `hits`, `misses`, `evictions`, `expirations`, `size`, `capacity`, plus `hit_rate`.
- **`TimeProvider` (Protocol):** Injects `now() -> float` (`SystemTimeProvider` uses `time.monotonic()`, `FakeTimeProvider` enables deterministic TTL testing).

### Key Invariants
1. **DLL Order Invariant:** `head.next` is always the **Most Recently Used (MRU)** entry; `tail.prev` is always the **Least Recently Used (LRU)** entry.
2. **Map-List Bijection:** `len(self._entries) <= self._capacity`, and every node in `_entries.values()` is linked between `head` and `tail` exactly once.
3. **TTL Monotonicity:** Expiration uses monotonic clock (`time.monotonic()`) so NTP wall-clock jumps never prematurely expire or infinitely retain keys.
4. **Deadlock-Free Callbacks:** Eviction callbacks are invoked **after releasing the lock** (or with collected events list) so a callback that reads/writes the cache or acquires another lock cannot deadlock.

---

## 3. UML Class Diagram

```mermaid
classDiagram
    class EvictionReason {
        <<enumeration>>
        CAPACITY
        EXPIRED
        MANUAL_DELETE
        CLEARED
    }

    class TimeProvider {
        <<interface>>
        +now() float
    }

    class CacheEntry~K, V~ {
        +key: K
        +value: V
        +expires_at: float | None
        +prev: CacheEntry | None
        +next: CacheEntry | None
    }

    class EvictionEvent~K, V~ {
        +key: K
        +value: V
        +reason: EvictionReason
        +timestamp: float
    }

    class CacheStats {
        +hits: int
        +misses: int
        +evictions: int
        +expirations: int
        +size: int
        +capacity: int
        +hit_rate() float
    }

    class LRUCache~K, V~ {
        -_capacity: int
        -_default_ttl: float | None
        -_entries: dict~K, CacheEntry~
        -_head: CacheEntry
        -_tail: CacheEntry
        -_lock: RLock
        -_clock: TimeProvider
        +get(key: K) V | None
        +put(key: K, value: V, ttl_seconds: float | None) void
        +delete(key: K) bool
        +peek(key: K) V | None
        +purge_expired() int
        +stats() CacheStats
    }

    class ShardedLRUCache~K, V~ {
        -_shards: list~LRUCache~K, V~~
        +get(key: K) V | None
        +put(key: K, value: V, ttl_seconds: float | None) void
        +delete(key: K) bool
        +purge_expired() int
        +stats() CacheStats
    }

    class CacheAsideService~K, V~ {
        -_cache: LRUCache | ShardedLRUCache
        -_loader: Callable
        -_in_flight: dict~K, _InFlightCall~
        +get_or_load(key: K, ttl_seconds: float | None) V | None
        +invalidate(key: K) bool
    }

    LRUCache --> CacheEntry : manages
    LRUCache --> TimeProvider : uses
    LRUCache --> EvictionEvent : emits
    LRUCache --> CacheStats : reports
    ShardedLRUCache *-- LRUCache : N shards
    CacheAsideService --> ShardedLRUCache : wraps
```

---

## 4. Design Patterns & Why

1. **Sentinel Doubly Linked List + HashMap:**
   - *Why:* Python's `OrderedDict` works in interviews if allowed, but implementing the sentinel `head`/`tail` DLL explicitly proves O(1) mechanics and avoids edge-case `if node is head` / `if node is tail` branches.
2. **Sharded Lock Striping (`ShardedLRUCache`):**
   - *Why:* A single `RLock` serializes all reads (since `get` mutates DLL pointers!). Partitioning into `N` independent `LRUCache` shards (`hash(key) % N`) reduces lock contention by `N`x on multi-core CPUs.
   - *Tradeoff:* Eviction is *per-shard* LRU rather than strict global LRU, which is standard in production caches (Caffeine, Go groupcache, Memcached slabs).
3. **Dependency Injection (`TimeProvider`, `on_evict`, `loader`):**
   - *Why:* Avoids global mutable singletons and `time.sleep()` in unit tests; `FakeTimeProvider` tests 1-hour TTLs in 0.1ms.
4. **Singleflight (Request Coalescing) in `CacheAsideService`:**
   - *Why:* Prevents cache stampedes when N threads miss the same key simultaneously by sharing one `_InFlightCall` (`threading.Event` + result/error holder).

---

## 5. Runnable Code Layout

```text
07.lru-cache/src/
├── enums.py            # EvictionReason
├── models.py           # CacheEntry, EvictionEvent, CacheStats, TimeProvider
├── cache.py            # LRUCache (O(1) DLL+Dict) & ShardedLRUCache
├── service.py          # CacheAsideService with Singleflight & negative caching
├── main.py             # End-to-end simulation
└── test_lru_cache.py   # Unit & ThreadPoolExecutor concurrency tests
```

---

## 6. Concurrency Invariants, Edge Cases & Extensions

- **Read Promotion Mutates State:** Unlike a plain dict, `LRU.get()` moves the node to MRU. Therefore, `get()` **must** acquire the shard lock (cannot use a shared reader lock without upgrading).
- **Outside-Lock Eviction Callback:** Collecting `EvictionEvent`s inside the lock and invoking `on_evict(event)` *after* `with self._lock:` prevents deadlocks if the callback logs, updates metrics, or touches another shard.
- **Edge Cases Handled:**
  - `capacity <= 0` or `ttl_seconds <= 0` -> raises `ValueError` immediately (fail-fast).
  - `put()` on an existing key updates `value` + `expires_at` and moves to MRU without growing size.
  - `get()` on an expired key removes it, increments `misses` and `expirations`, emits `EvictionReason.EXPIRED`, and returns `None`.
  - `peek(key)` inspects without promoting to MRU (useful for debugging/admin).
- **Extensions:**
  - **W-TinyLFU / Segmented LRU:** Add a small "probation" list and "protected" list to resist one-hit-wonder scan pollution.
  - **Memory-Bounded Eviction:** Track `entry.weight_bytes` instead of item count so large values evict proportionally.
