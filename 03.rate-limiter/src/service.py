import threading
import time
from typing import Callable, Optional
from factory import RateLimiterFactory
from interfaces import IRateLimiter
from models import FailPolicy, RateLimitConfig, RateLimitResult, RateLimitType, User
from storage import IRateLimitStore


class RateLimiterService:
    """Thread-safe service managing per-algorithm limiters and fail-open / fail-closed policy."""

    def __init__(
        self,
        store: IRateLimitStore,
        clock: Callable[[], float] = time.time,
        default_fail_policy: FailPolicy = FailPolicy.FAIL_OPEN,
    ):
        self._store = store
        self._clock = clock
        self._default_fail_policy = default_fail_policy
        self._limiters: dict[RateLimitType, IRateLimiter] = {}
        self._lock = threading.Lock()

    def _get_limiter(self, limiter_type: RateLimitType) -> IRateLimiter:
        with self._lock:
            limiter = self._limiters.get(limiter_type)
            if limiter is None:
                limiter = RateLimiterFactory.create(limiter_type, self._store, self._clock)
                self._limiters[limiter_type] = limiter
            return limiter

    def allow_request(
        self,
        user: User,
        endpoint: str,
        limiter_type: RateLimitType,
        config: RateLimitConfig,
        fail_policy: Optional[FailPolicy] = None,
    ) -> RateLimitResult:
        policy = fail_policy or self._default_fail_policy
        identifier = f"{endpoint}:{user.tier.value}:{user.user_id}"
        limiter = self._get_limiter(limiter_type)
        try:
            return limiter.allow_request(identifier, config)
        except Exception:
            # Graceful degradation: fail-open protects availability on Redis outage;
            # fail-closed protects security-sensitive endpoints (OTP, login, payments).
            now = self._clock()
            allow = policy == FailPolicy.FAIL_OPEN
            return RateLimitResult(
                allowed=allow,
                limit=config.max_requests,
                remaining=config.max_requests if allow else 0,
                reset_at=now + config.window_seconds,
                retry_after_seconds=0.0 if allow else float(config.window_seconds),
                degraded=True,
            )
