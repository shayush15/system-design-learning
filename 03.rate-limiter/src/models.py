from dataclasses import dataclass
from enum import Enum
import math


class UserTier(Enum):
    FREE = "FREE"
    PRO = "PRO"
    ENTERPRISE = "ENTERPRISE"


class RateLimitType(Enum):
    TOKEN_BUCKET = "TOKEN_BUCKET"
    LEAKY_BUCKET = "LEAKY_BUCKET"
    FIXED_WINDOW = "FIXED_WINDOW"
    SLIDING_WINDOW_LOG = "SLIDING_WINDOW_LOG"
    SLIDING_WINDOW_COUNTER = "SLIDING_WINDOW_COUNTER"


class FailPolicy(Enum):
    FAIL_OPEN = "FAIL_OPEN"      # Prioritize availability (e.g., public catalog APIs)
    FAIL_CLOSED = "FAIL_CLOSED"  # Prioritize security (e.g., login, OTP, payments)


@dataclass(frozen=True)
class User:
    user_id: str
    tier: UserTier = UserTier.FREE


@dataclass(frozen=True)
class RateLimitConfig:
    max_requests: int
    window_seconds: int
    burst_capacity: int | None = None  # Used by Token/Leaky Bucket; defaults to max_requests

    def __post_init__(self) -> None:
        if self.max_requests <= 0:
            raise ValueError("max_requests must be > 0")
        if self.window_seconds <= 0:
            raise ValueError("window_seconds must be > 0")
        if self.burst_capacity is not None and self.burst_capacity <= 0:
            raise ValueError("burst_capacity must be > 0")

    @property
    def effective_capacity(self) -> int:
        return self.burst_capacity or self.max_requests


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    limit: int
    remaining: int
    reset_at: float
    retry_after_seconds: float = 0.0
    degraded: bool = False  # True if decision came from Fail-Open/Closed fallback

    def to_http_headers(self) -> dict[str, str]:
        """Standard rate-limit response headers (plus Retry-After on HTTP 429)."""
        headers = {
            "X-RateLimit-Limit": str(self.limit),
            "X-RateLimit-Remaining": str(max(0, self.remaining)),
            "X-RateLimit-Reset": str(int(math.ceil(self.reset_at))),
        }
        if not self.allowed:
            headers["Retry-After"] = str(max(1, int(math.ceil(self.retry_after_seconds))))
        return headers
