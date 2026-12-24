from abc import ABC, abstractmethod
from models import RateLimitConfig, RateLimitResult


class IRateLimiter(ABC):
    @abstractmethod
    def allow_request(self, identifier: str, config: RateLimitConfig) -> RateLimitResult:
        pass
