import time
from typing import Callable
from interfaces import IRateLimiter
from models import RateLimitConfig, RateLimitResult
from storage import IRateLimitStore


class _BaseStoreRateLimiter(IRateLimiter):
    def __init__(self, store: IRateLimitStore, clock: Callable[[], float] = time.time):
        self._store = store
        self._clock = clock


class TokenBucketRateLimiter(_BaseStoreRateLimiter):
    def allow_request(self, identifier: str, config: RateLimitConfig) -> RateLimitResult:
        return self._store.token_bucket(f"rl:tb:{identifier}", config, self._clock())


class LeakyBucketRateLimiter(_BaseStoreRateLimiter):
    def allow_request(self, identifier: str, config: RateLimitConfig) -> RateLimitResult:
        return self._store.leaky_bucket(f"rl:lb:{identifier}", config, self._clock())


class FixedWindowRateLimiter(_BaseStoreRateLimiter):
    def allow_request(self, identifier: str, config: RateLimitConfig) -> RateLimitResult:
        return self._store.fixed_window(f"rl:fw:{identifier}", config, self._clock())


class SlidingWindowLogRateLimiter(_BaseStoreRateLimiter):
    def allow_request(self, identifier: str, config: RateLimitConfig) -> RateLimitResult:
        return self._store.sliding_window_log(f"rl:swl:{identifier}", config, self._clock())


class SlidingWindowCounterRateLimiter(_BaseStoreRateLimiter):
    def allow_request(self, identifier: str, config: RateLimitConfig) -> RateLimitResult:
        return self._store.sliding_window_counter(f"rl:swc:{identifier}", config, self._clock())
