# Rate Limiter - Low-Level Design (LLD) & Interview Guide

## 1. Requirements (Interview Pitch)

### Functional Requirements
- **Identifier-Based Rate Limiting & Throttling Feedback:** Rate limit requests using unique identifiers (`userId`, IP, or API key) and return throttling feedback (`True` if allowed, `False` or HTTP 429 status if blocked).
- **Configurable Rules:** Support different rate-limiting algorithms (`TOKEN_BUCKET`, `FIXED_WINDOW`, `SLIDING_WINDOW_LOG`, `SLIDING_WINDOW_COUNTER`) and custom limits per user tier (e.g., Free vs Premium).
- **Dynamic Configuration:** Assign different configs (`RateLimitConfig`) per rule or endpoint.

### Non-Functional Requirements
- **Low Latency:** Distributed state lookups and evaluations must add minimal overhead (< 5ms).
- **Distributed Synchronization:** Use Redis or a shared cache store to ensure rate-limiting counts remain consistent across a multi-instance service cluster.
- **Extensibility:** Easily plug in storage engines and algorithms using design patterns.

---

## 2. UML Class Diagram

```mermaid
classDiagram
    direction LR

    class UserTier {
        <<enumeration>>
        FREE
        PREMIUM
    }

    class RateLimitType {
        <<enumeration>>
        TOKEN_BUCKET
        FIXED_WINDOW
        SLIDING_WINDOW_LOG
        SLIDING_WINDOW_COUNTER
    }

    class User {
        +String userId
        +UserTier tier
    }

    class RateLimitConfig {
        +int maxRequests
        +int windowInSeconds
    }

    class IStorage {
        <<interface>>
        +get(String key)
        +set(String key, Object value, int ttl)
    }

    class RedisStorage {
        -redisClient
        +get(String key)
        +set(String key, Object value, int ttl)
    }

    class IRateLimiter {
        <<interface>>
        +allowRequest(String identifier, RateLimitConfig config) boolean
    }

    class TokenBucketRateLimiter {
        -IStorage storage
        +allowRequest(String identifier, RateLimitConfig config) boolean
    }

    class FixedWindowRateLimiter {
        -IStorage storage
        +allowRequest(String identifier, RateLimitConfig config) boolean
    }

    class SlidingWindowLogRateLimiter {
        -IStorage storage
        +allowRequest(String identifier, RateLimitConfig config) boolean
    }

    class SlidingWindowCounterRateLimiter {
        -IStorage storage
        +allowRequest(String identifier, RateLimitConfig config) boolean
    }

    class RateLimiterFactory {
        +createRateLimiter(RateLimitType type, IStorage storage) IRateLimiter
    }

    class RateLimiterService {
        -Map<RateLimitType, IRateLimiter> rateLimiters
        -IStorage storage
        +allowRequest(User user, RateLimitType type, RateLimitConfig config) boolean
    }

    User --> UserTier : has
    RateLimiterService --> IRateLimiter : delegates to
    RateLimiterService --> IStorage : uses
    IStorage <|.. RedisStorage : implements
    TokenBucketRateLimiter --> IStorage : uses
    FixedWindowRateLimiter --> IStorage : uses
    SlidingWindowLogRateLimiter --> IStorage : uses
    SlidingWindowCounterRateLimiter --> IStorage : uses
    RateLimiterFactory ..> IRateLimiter : creates
```

---

## 3. Python Service Implementation Structure

### `Prep/System Design/system-design-learning/rate-limiter/src/models.py`
```python
from enum import Enum
from dataclasses import dataclass

class UserTier(Enum):
    FREE = "FREE"
    PREMIUM = "PREMIUM"

class RateLimitType(Enum):
    TOKEN_BUCKET = "TOKEN_BUCKET"
    FIXED_WINDOW = "FIXED_WINDOW"
    SLIDING_WINDOW_LOG = "SLIDING_WINDOW_LOG"
    SLIDING_WINDOW_COUNTER = "SLIDING_WINDOW_COUNTER"

@dataclass
class User:
    userId: str
    tier: UserTier

@dataclass
class RateLimitConfig:
    maxRequests: int
    windowInSeconds: int
```

### `Prep/System Design/system-design-learning/rate-limiter/src/storage.py`
```python
from abc import ABC, abstractmethod

class IStorage(ABC):
    @abstractmethod
    def get(self, key: str):
        pass

    @abstractmethod
    def set(self, key: str, value, ttl: int = None):
        pass

class RedisStorage(IStorage):
    def __init__(self, redis_client):
        self.redis = redis_client

    def get(self, key: str):
        # Fetch from Redis cluster / connection
        return self.redis.get(key)

    def set(self, key: str, value, ttl: int = None):
        if ttl:
            self.redis.setex(key, ttl, value)
        else:
            self.redis.set(key, value)
```

### `Prep/System Design/system-design-learning/rate-limiter/src/interfaces.py`
```python
from abc import ABC, abstractmethod
from .models import RateLimitConfig

class IRateLimiter(ABC):
    @abstractmethod
    def allowRequest(self, identifier: str, config: RateLimitConfig) -> bool:
        pass
```

### `Prep/System Design/system-design-learning/rate-limiter/src/limiters.py`
```python
import time
from .interfaces import IRateLimiter
from .models import RateLimitConfig
from .storage import IStorage

class TokenBucketRateLimiter(IRateLimiter):
    def __init__(self, storage: IStorage):
        self.storage = storage

    def allowRequest(self, identifier: str, config: RateLimitConfig) -> bool:
        current_time = time.time()
        key = f"rate_limit:token_bucket:{identifier}"
        capacity = config.maxRequests
        refill_rate = config.maxRequests / config.windowInSeconds

        data = self.storage.get(key)
        if not data:
            tokens = capacity
            last_updated = current_time
        else:
            tokens, last_updated = data
            elapsed = current_time - last_updated
            tokens = min(capacity, tokens + (elapsed * refill_rate))
            last_updated = current_time

        if tokens < 1:
            return False

        tokens -= 1
        self.storage.set(key, (tokens, last_updated), ttl=config.windowInSeconds)
        return True

class FixedWindowRateLimiter(IRateLimiter):
    def __init__(self, storage: IStorage):
        self.storage = storage

    def allowRequest(self, identifier: str, config: RateLimitConfig) -> bool:
        # Implementation for fixed window counter using storage
        return True

class SlidingWindowLogRateLimiter(IRateLimiter):
    def __init__(self, storage: IStorage):
        self.storage = storage

    def allowRequest(self, identifier: str, config: RateLimitConfig) -> bool:
        # Implementation for sliding window logs using storage
        return True

class SlidingWindowCounterRateLimiter(IRateLimiter):
    def __init__(self, storage: IStorage):
        self.storage = storage

    def allowRequest(self, identifier: str, config: RateLimitConfig) -> bool:
        # Implementation for sliding window counter using storage
        return True
```

### `Prep/System Design/system-design-learning/rate-limiter/src/factory.py`
```python
from .models import RateLimitType
from .interfaces import IRateLimiter
from .storage import IStorage
from .limiters import (
    TokenBucketRateLimiter,
    FixedWindowRateLimiter,
    SlidingWindowLogRateLimiter,
    SlidingWindowCounterRateLimiter
)

class RateLimiterFactory:
    @staticmethod
    def createRateLimiter(limiter_type: RateLimitType, storage: IStorage) -> IRateLimiter:
        if limiter_type == RateLimitType.TOKEN_BUCKET:
            return TokenBucketRateLimiter(storage)
        elif limiter_type == RateLimitType.FIXED_WINDOW:
            return FixedWindowRateLimiter(storage)
        elif limiter_type == RateLimitType.SLIDING_WINDOW_LOG:
            return SlidingWindowLogRateLimiter(storage)
        elif limiter_type == RateLimitType.SLIDING_WINDOW_COUNTER:
            return SlidingWindowCounterRateLimiter(storage)
        else:
            raise ValueError(f"Unknown rate limit type: {limiter_type}")
```

### `Prep/System Design/system-design-learning/rate-limiter/src/service.py`
```python
from .models import User, RateLimitType, RateLimitConfig
from .factory import RateLimiterFactory
from .storage import IStorage

class RateLimiterService:
    def __init__(self, storage: IStorage):
        self.storage = storage
        self.rateLimiters = {}

    def allow_request(self, user: User, type: RateLimitType, config: RateLimitConfig) -> bool:
        if type not in self.rateLimiters:
            self.rateLimiters[type] = RateLimiterFactory.createRateLimiter(type, self.storage)
        
        limiter = self.rateLimiters[type]
        # Rate limit based on user's unique identifier (userId)
        return limiter.allowRequest(user.userId, config)
```
