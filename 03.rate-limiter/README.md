# 03. Distributed Rate Limiter

High-Level Design (HLD), Low-Level Design (LLD), and runnable, atomic Python code covering **all 5 core rate-limiting algorithms** plus production **Redis Lua scripts**.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (capacity estimates, 5-algorithm comparison matrix, architecture, Redis Lua atomicity, hot keys, clock skew, multi-region tradeoffs, fail-open vs fail-closed, React `429` retry UX)
- [`lld.md`](lld.md) — Senior LLD guide (UML diagram, Strategy + Registry Factory + Ports/Adapters, Lua script walkthrough, concurrency & edge cases)
- `src/` — Runnable, dependency-free Python 3.10+ implementation + unit/concurrency tests:
  - [`models.py`](src/models.py) — `UserTier`, `RateLimitType`, `FailPolicy`, `RateLimitConfig`, `RateLimitResult` (`to_http_headers()`)
  - [`interfaces.py`](src/interfaces.py) — `IRateLimiter` interface (consistent `snake_case`)
  - [`storage.py`](src/storage.py) — Atomic **Redis Lua scripts**, `InMemoryAtomicStore`, and `RedisAtomicStore`
  - [`limiters.py`](src/limiters.py) — All 5 algorithms (`TokenBucket`, `LeakyBucket`, `FixedWindow`, `SlidingWindowLog`, `SlidingWindowCounter`)
  - [`factory.py`](src/factory.py) — Registry-based `RateLimiterFactory` (OCP-compliant)
  - [`service.py`](src/service.py) — `RateLimiterService` with Fail-Open / Fail-Closed degradation
  - [`main.py`](src/main.py) — Refill & Fixed-vs-Sliding boundary-burst simulation
  - [`test_rate_limiter.py`](src/test_rate_limiter.py) — `unittest` suite covering all algorithms, failure policies, and concurrency

## Run Locally
```bash
cd "03.rate-limiter/src"
python main.py
python -m unittest test_rate_limiter.py -v
```
