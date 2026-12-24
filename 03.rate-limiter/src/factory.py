import time
from typing import Callable
from interfaces import IRateLimiter
from limiters import (
    FixedWindowRateLimiter,
    LeakyBucketRateLimiter,
    SlidingWindowCounterRateLimiter,
    SlidingWindowLogRateLimiter,
    TokenBucketRateLimiter,
)
from models import RateLimitType
from storage import IRateLimitStore

LimiterBuilder = Callable[[IRateLimitStore, Callable[[], float]], IRateLimiter]


class RateLimiterFactory:
    """Registry-based Factory (Open/Closed Principle: register new algorithms without editing core logic)."""

    _REGISTRY: dict[RateLimitType, LimiterBuilder] = {
        RateLimitType.TOKEN_BUCKET: lambda store, clock: TokenBucketRateLimiter(store, clock),
        RateLimitType.LEAKY_BUCKET: lambda store, clock: LeakyBucketRateLimiter(store, clock),
        RateLimitType.FIXED_WINDOW: lambda store, clock: FixedWindowRateLimiter(store, clock),
        RateLimitType.SLIDING_WINDOW_LOG: lambda store, clock: SlidingWindowLogRateLimiter(store, clock),
        RateLimitType.SLIDING_WINDOW_COUNTER: lambda store, clock: SlidingWindowCounterRateLimiter(store, clock),
    }

    @classmethod
    def register(cls, limiter_type: RateLimitType, builder: LimiterBuilder) -> None:
        cls._REGISTRY[limiter_type] = builder

    @classmethod
    def create(
        cls,
        limiter_type: RateLimitType,
        store: IRateLimitStore,
        clock: Callable[[], float] = time.time,
    ) -> IRateLimiter:
        builder = cls._REGISTRY.get(limiter_type)
        if builder is None:
            raise ValueError(f"Unsupported rate limiter type: {limiter_type}")
        return builder(store, clock)
