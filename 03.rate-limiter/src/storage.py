import math
import threading
import uuid
from abc import ABC, abstractmethod
from collections import deque
from models import RateLimitConfig, RateLimitResult


# ---------------------------------------------------------------------------
# Atomic Redis Lua Scripts (Zero Lost-Update Race Conditions!)
# In production, Redis executes each Lua script atomically on a single thread.
# Always use Redis server TIME (or pass consistent gateway epoch) to avoid
# clock skew across horizontally scaled API gateway pods.
# ---------------------------------------------------------------------------

TOKEN_BUCKET_LUA = """
local key = KEYS[1]
local capacity = tonumber(ARGV[1])
local refill_rate = tonumber(ARGV[2])
local now = tonumber(ARGV[3])
local ttl = tonumber(ARGV[4])

local data = redis.call('HMGET', key, 'tokens', 'last_updated')
local tokens = tonumber(data[1])
local last_updated = tonumber(data[2])

if not tokens then
    tokens = capacity
    last_updated = now
else
    local elapsed = math.max(0, now - last_updated)
    tokens = math.min(capacity, tokens + elapsed * refill_rate)
    last_updated = now
end

local allowed = 0
local retry_after = 0
if tokens >= 1 then
    tokens = tokens - 1
    allowed = 1
else
    retry_after = (1 - tokens) / refill_rate
end

redis.call('HMSET', key, 'tokens', tokens, 'last_updated', last_updated)
redis.call('EXPIRE', key, ttl)
local reset_at = now + ((capacity - tokens) / refill_rate)
return {allowed, math.floor(tokens), reset_at, retry_after}
"""

FIXED_WINDOW_LUA = """
local key = KEYS[1]
local max_requests = tonumber(ARGV[1])
local window_seconds = tonumber(ARGV[2])

local count = redis.call('INCR', key)
if count == 1 then
    redis.call('EXPIRE', key, window_seconds)
end
local ttl = redis.call('TTL', key)
local allowed = 0
if count <= max_requests then
    allowed = 1
end
return {allowed, math.max(0, max_requests - count), ttl}
"""

SLIDING_WINDOW_LOG_LUA = """
local key = KEYS[1]
local max_requests = tonumber(ARGV[1])
local window_seconds = tonumber(ARGV[2])
local now = tonumber(ARGV[3])
local member = ARGV[4]

redis.call('ZREMRANGEBYSCORE', key, '-inf', now - window_seconds)
local current = redis.call('ZCARD', key)

local allowed = 0
local retry_after = 0
if current < max_requests then
    redis.call('ZADD', key, now, member)
    current = current + 1
    allowed = 1
else
    local oldest = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
    if oldest[2] then
        retry_after = math.max(0, (tonumber(oldest[2]) + window_seconds) - now)
    end
end
redis.call('EXPIRE', key, window_seconds)
return {allowed, math.max(0, max_requests - current), now + window_seconds, retry_after}
"""

SLIDING_WINDOW_COUNTER_LUA = """
local curr_key = KEYS[1]
local prev_key = KEYS[2]
local max_requests = tonumber(ARGV[1])
local window_seconds = tonumber(ARGV[2])
local elapsed_in_window = tonumber(ARGV[3])

local curr_count = tonumber(redis.call('GET', curr_key) or '0')
local prev_count = tonumber(redis.call('GET', prev_key) or '0')
local weight = (window_seconds - elapsed_in_window) / window_seconds
local estimated = curr_count + (prev_count * weight)

local allowed = 0
if (estimated + 1) <= max_requests then
    curr_count = redis.call('INCR', curr_key)
    if curr_count == 1 then
        redis.call('EXPIRE', curr_key, window_seconds * 2)
    end
    estimated = curr_count + (prev_count * weight)
    allowed = 1
end
local remaining = math.max(0, math.floor(max_requests - estimated))
local retry_after = (allowed == 1) and 0 or (window_seconds - elapsed_in_window)
return {allowed, remaining, retry_after}
"""


class IRateLimitStore(ABC):
    """Atomic store contract implemented by InMemoryAtomicStore (local/tests) and RedisAtomicStore (prod)."""

    @abstractmethod
    def token_bucket(self, key: str, config: RateLimitConfig, now: float) -> RateLimitResult: ...

    @abstractmethod
    def leaky_bucket(self, key: str, config: RateLimitConfig, now: float) -> RateLimitResult: ...

    @abstractmethod
    def fixed_window(self, key: str, config: RateLimitConfig, now: float) -> RateLimitResult: ...

    @abstractmethod
    def sliding_window_log(self, key: str, config: RateLimitConfig, now: float) -> RateLimitResult: ...

    @abstractmethod
    def sliding_window_counter(self, key: str, config: RateLimitConfig, now: float) -> RateLimitResult: ...


class InMemoryAtomicStore(IRateLimitStore):
    """Thread-safe atomic in-memory backend mirroring Redis Lua semantics (zero dependencies)."""

    def __init__(self):
        self._lock = threading.Lock()
        self._token_buckets: dict[str, tuple[float, float]] = {}
        self._leaky_buckets: dict[str, tuple[float, float]] = {}
        self._fixed_windows: dict[str, int] = {}
        self._logs: dict[str, deque[float]] = {}
        self._sliding_counters: dict[str, int] = {}

    def token_bucket(self, key: str, config: RateLimitConfig, now: float) -> RateLimitResult:
        capacity = float(config.effective_capacity)
        refill_rate = config.max_requests / config.window_seconds
        with self._lock:
            state = self._token_buckets.get(key)
            if state is None:
                tokens, last_updated = capacity, now
            else:
                tokens, last_updated = state
                elapsed = max(0.0, now - last_updated)
                tokens = min(capacity, tokens + elapsed * refill_rate)
                last_updated = now

            if tokens >= 1.0:
                tokens -= 1.0
                allowed = True
                retry_after = 0.0
            else:
                allowed = False
                retry_after = (1.0 - tokens) / refill_rate

            self._token_buckets[key] = (tokens, last_updated)
            reset_at = now + ((capacity - tokens) / refill_rate)
            return RateLimitResult(
                allowed=allowed,
                limit=config.max_requests,
                remaining=int(math.floor(tokens)),
                reset_at=reset_at,
                retry_after_seconds=retry_after,
            )

    def leaky_bucket(self, key: str, config: RateLimitConfig, now: float) -> RateLimitResult:
        capacity = float(config.effective_capacity)
        leak_rate = config.max_requests / config.window_seconds
        with self._lock:
            state = self._leaky_buckets.get(key)
            if state is None:
                water, last_updated = 0.0, now
            else:
                water, last_updated = state
                elapsed = max(0.0, now - last_updated)
                water = max(0.0, water - elapsed * leak_rate)
                last_updated = now

            if water + 1.0 <= capacity:
                water += 1.0
                allowed = True
                retry_after = 0.0
            else:
                allowed = False
                retry_after = (water + 1.0 - capacity) / leak_rate

            self._leaky_buckets[key] = (water, last_updated)
            remaining = int(math.floor(capacity - water))
            reset_at = now + (water / leak_rate)
            return RateLimitResult(
                allowed=allowed,
                limit=config.max_requests,
                remaining=max(0, remaining),
                reset_at=reset_at,
                retry_after_seconds=retry_after,
            )

    def fixed_window(self, key: str, config: RateLimitConfig, now: float) -> RateLimitResult:
        window_id = int(now // config.window_seconds)
        window_key = f"{key}:{window_id}"
        window_end = (window_id + 1) * config.window_seconds
        with self._lock:
            count = self._fixed_windows.get(window_key, 0) + 1
            self._fixed_windows[window_key] = count
            allowed = count <= config.max_requests
            remaining = max(0, config.max_requests - count)
            retry_after = 0.0 if allowed else max(0.0, window_end - now)
            return RateLimitResult(
                allowed=allowed,
                limit=config.max_requests,
                remaining=remaining,
                reset_at=window_end,
                retry_after_seconds=retry_after,
            )

    def sliding_window_log(self, key: str, config: RateLimitConfig, now: float) -> RateLimitResult:
        cutoff = now - config.window_seconds
        with self._lock:
            timestamps = self._logs.setdefault(key, deque())
            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()

            if len(timestamps) < config.max_requests:
                timestamps.append(now)
                allowed = True
                retry_after = 0.0
            else:
                allowed = False
                retry_after = max(0.0, (timestamps[0] + config.window_seconds) - now)

            remaining = max(0, config.max_requests - len(timestamps))
            return RateLimitResult(
                allowed=allowed,
                limit=config.max_requests,
                remaining=remaining,
                reset_at=now + config.window_seconds,
                retry_after_seconds=retry_after,
            )

    def sliding_window_counter(self, key: str, config: RateLimitConfig, now: float) -> RateLimitResult:
        w = config.window_seconds
        window_id = int(now // w)
        elapsed_in_window = now - (window_id * w)
        weight = (w - elapsed_in_window) / w
        curr_key = f"{key}:{window_id}"
        prev_key = f"{key}:{window_id - 1}"
        window_end = (window_id + 1) * w

        with self._lock:
            curr_count = self._sliding_counters.get(curr_key, 0)
            prev_count = self._sliding_counters.get(prev_key, 0)
            estimated = curr_count + (prev_count * weight)

            # Check (estimated + 1 <= max_requests) so admitting this request does not breach the limit.
            if (estimated + 1.0) <= config.max_requests:
                curr_count += 1
                self._sliding_counters[curr_key] = curr_count
                estimated = curr_count + (prev_count * weight)
                allowed = True
                retry_after = 0.0
            else:
                allowed = False
                retry_after = max(0.0, window_end - now)

            remaining = max(0, int(math.floor(config.max_requests - estimated)))
            return RateLimitResult(
                allowed=allowed,
                limit=config.max_requests,
                remaining=remaining,
                reset_at=window_end,
                retry_after_seconds=retry_after,
            )


class RedisAtomicStore(IRateLimitStore):
    """Production adapter executing pre-registered Lua scripts atomically on Redis.

    Pass any `redis.Redis` / `redis.cluster.RedisCluster` client. Scripts are loaded
    once via `register_script` (uses EVALSHA to save network bandwidth).
    """

    def __init__(self, redis_client):
        self._redis = redis_client
        self._token_bucket = redis_client.register_script(TOKEN_BUCKET_LUA)
        self._fixed_window = redis_client.register_script(FIXED_WINDOW_LUA)
        self._sliding_log = redis_client.register_script(SLIDING_WINDOW_LOG_LUA)
        self._sliding_counter = redis_client.register_script(SLIDING_WINDOW_COUNTER_LUA)

    def token_bucket(self, key: str, config: RateLimitConfig, now: float) -> RateLimitResult:
        cap = config.effective_capacity
        refill_rate = config.max_requests / config.window_seconds
        ttl = max(1, int(math.ceil(cap / refill_rate)) * 2)
        allowed, remaining, reset_at, retry_after = self._token_bucket(
            keys=[key], args=[cap, refill_rate, now, ttl]
        )
        return RateLimitResult(bool(allowed), config.max_requests, int(remaining), float(reset_at), float(retry_after))

    def leaky_bucket(self, key: str, config: RateLimitConfig, now: float) -> RateLimitResult:
        raise NotImplementedError("Mirror token_bucket Lua script tracking water level for production Redis")

    def fixed_window(self, key: str, config: RateLimitConfig, now: float) -> RateLimitResult:
        window_id = int(now // config.window_seconds)
        window_key = f"{key}:{window_id}"
        allowed, remaining, ttl = self._fixed_window(
            keys=[window_key], args=[config.max_requests, config.window_seconds]
        )
        reset_at = (window_id + 1) * config.window_seconds
        return RateLimitResult(
            bool(allowed),
            config.max_requests,
            int(remaining),
            reset_at,
            0.0 if allowed else max(0.0, float(ttl)),
        )

    def sliding_window_log(self, key: str, config: RateLimitConfig, now: float) -> RateLimitResult:
        member = f"{now}:{uuid.uuid4().hex[:8]}"
        allowed, remaining, reset_at, retry_after = self._sliding_log(
            keys=[key], args=[config.max_requests, config.window_seconds, now, member]
        )
        return RateLimitResult(bool(allowed), config.max_requests, int(remaining), float(reset_at), float(retry_after))

    def sliding_window_counter(self, key: str, config: RateLimitConfig, now: float) -> RateLimitResult:
        w = config.window_seconds
        window_id = int(now // w)
        elapsed_in_window = now - (window_id * w)
        allowed, remaining, retry_after = self._sliding_counter(
            keys=[f"{key}:{window_id}", f"{key}:{window_id - 1}"],
            args=[config.max_requests, w, elapsed_in_window],
        )
        return RateLimitResult(
            bool(allowed),
            config.max_requests,
            int(remaining),
            (window_id + 1) * w,
            float(retry_after),
        )
