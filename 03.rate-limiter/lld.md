# Distributed Rate Limiter — Low-Level Design (LLD)

## 1. 45-Minute LLD Interview Flow
1. **Clarify Requirements & Algorithms** (per-user/tier/endpoint rules, burst tolerance, atomic counters, HTTP `429` headers, fail-open vs fail-closed).
2. **Core Entities & Interfaces** (`User`, `RateLimitConfig`, `RateLimitResult`, `FailPolicy`, `IRateLimiter`, `IRateLimitStore`).
3. **UML Class Diagram**.
4. **Design Patterns** (Strategy, Registry Factory, Ports/Adapters, Middleware/Proxy).
5. **Atomicity (Lua Scripts), Edge Cases & Unit Testing**.

---

## 2. UML Class Diagram

```mermaid
classDiagram
    direction LR

    class RateLimiterService {
        -IRateLimitStore _store
        -dict~RateLimitType, IRateLimiter~ _limiters
        -FailPolicy _default_fail_policy
        +allow_request(User, str endpoint, RateLimitType, RateLimitConfig, FailPolicy) RateLimitResult
    }

    class RateLimiterFactory {
        -dict~RateLimitType, Callable~ _REGISTRY
        +register(RateLimitType, Callable)
        +create(RateLimitType, IRateLimitStore, Callable clock) IRateLimiter
    }

    class IRateLimiter {
        <<interface>>
        +allow_request(str identifier, RateLimitConfig) RateLimitResult
    }

    class TokenBucketRateLimiter
    class LeakyBucketRateLimiter
    class FixedWindowRateLimiter
    class SlidingWindowLogRateLimiter
    class SlidingWindowCounterRateLimiter

    class IRateLimitStore {
        <<interface>>
        +token_bucket(str key, RateLimitConfig, float now) RateLimitResult
        +leaky_bucket(str key, RateLimitConfig, float now) RateLimitResult
        +fixed_window(str key, RateLimitConfig, float now) RateLimitResult
        +sliding_window_log(str key, RateLimitConfig, float now) RateLimitResult
        +sliding_window_counter(str key, RateLimitConfig, float now) RateLimitResult
    }

    class InMemoryAtomicStore
    class RedisAtomicStore

    class RateLimitConfig {
        +int max_requests
        +int window_seconds
        +int burst_capacity
        +effective_capacity() int
    }

    class RateLimitResult {
        +bool allowed
        +int limit
        +int remaining
        +float reset_at
        +float retry_after_seconds
        +bool degraded
        +to_http_headers() dict
    }

    RateLimiterService --> IRateLimiter : delegates
    RateLimiterService ..> RateLimiterFactory : creates lazily
    RateLimiterFactory ..> IRateLimiter : instantiates
    IRateLimiter <|.. TokenBucketRateLimiter
    IRateLimiter <|.. LeakyBucketRateLimiter
    IRateLimiter <|.. FixedWindowRateLimiter
    IRateLimiter <|.. SlidingWindowLogRateLimiter
    IRateLimiter <|.. SlidingWindowCounterRateLimiter
    IRateLimiter --> IRateLimitStore : atomic ops
    IRateLimitStore <|.. InMemoryAtomicStore
    IRateLimitStore <|.. RedisAtomicStore
    IRateLimiter ..> RateLimitConfig : reads
    IRateLimiter ..> RateLimitResult : returns
```

---

## 3. Design Patterns & Why

1. **Strategy Pattern (`IRateLimiter`):** Swap between all 5 algorithms cleanly without touching gateway middleware.
2. **Registry-Based Factory (`RateLimiterFactory`):** Adding a 6th algorithm only requires registering a builder — zero `if/elif` edits (Open/Closed Principle).
3. **Ports & Adapters / DIP (`IRateLimitStore`):** Tests use `InMemoryAtomicStore` + injectable `FakeClock` (deterministic, zero `time.sleep` flakiness!). Production injects `RedisAtomicStore` backed by Lua scripts.
4. **Why Push Logic into `IRateLimitStore` Instead of `store.get()` / `store.set()`?**
   - Putting `get()` → compute → `set()` inside Python causes **distributed lost-update races**.
   - Expressing each algorithm as an **atomic store operation** maps 1:1 to a single Redis Lua `EVALSHA` round trip (in production) and a single `threading.Lock` critical section (in memory).

---

## 4. Runnable Code Layout (`03.rate-limiter/src/`)

| File | Responsibility |
| :--- | :--- |
| [`src/models.py`](src/models.py) | `UserTier`, `RateLimitType`, `FailPolicy`, `User`, `RateLimitConfig`, `RateLimitResult` (`to_http_headers()`) |
| [`src/interfaces.py`](src/interfaces.py) | `IRateLimiter` ABC (consistent `snake_case`) |
| [`src/storage.py`](src/storage.py) | Embedded Redis Lua scripts + `InMemoryAtomicStore` + `RedisAtomicStore` |
| [`src/limiters.py`](src/limiters.py) | All 5 limiter classes with injectable `clock` |
| [`src/factory.py`](src/factory.py) | Registry-based `RateLimiterFactory` |
| [`src/service.py`](src/service.py) | Thread-safe `RateLimiterService` with Fail-Open / Fail-Closed fallback |
| [`src/main.py`](src/main.py) | Token refill + Fixed-vs-Sliding boundary-burst demo |
| [`src/test_rate_limiter.py`](src/test_rate_limiter.py) | `unittest` suite (all 5 algorithms, headers, fail policies, concurrency) |

---

## 5. Edge Cases & Concurrency Notes
- **Member uniqueness in Redis Sorted Set (`SlidingWindowLog`):** Uses `f"{now}:{uuid4}"` so two requests arriving at the same sub-millisecond timestamp don't overwrite each other!
- **Negative elapsed time protection:** `max(0.0, now - last_updated)` guards against tiny NTP backward jumps.
- **Invalid config fail-fast:** `RateLimitConfig.__post_init__` rejects `<= 0` limits or windows immediately.
- **Degraded signal:** `RateLimitResult.degraded = True` lets middleware emit metrics/alerts whenever fail-open or fail-closed fallback triggers.
- **TTL sizing:** `TokenBucket` TTL is `ceil(capacity / refill_rate) * 2` so idle buckets self-evict without resetting active users early.
- **Consistent key scoping:** `f"{endpoint}:{user.tier.value}:{user.user_id}"` ensures hitting `/search` doesn't consume `/checkout` quota (and upgrading a user's tier cleanly starts a new quota bucket!).

### Extensions to Mention
- **Multi-rule evaluation:** Evaluate global IP limit + per-user limit + per-endpoint limit in a single pipeline (fail if *any* rejects).
- **Weighted / cost-based tokens:** Expensive GraphQL or LLM endpoints consume `cost = N` tokens instead of `1`.
- **FastAPI Middleware adapter:** Wrap `RateLimiterService.allow_request()` to attach headers and return `JSONResponse(status_code=429, headers=result.to_http_headers())`.
