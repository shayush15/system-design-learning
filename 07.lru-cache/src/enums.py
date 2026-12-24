from enum import Enum


class EvictionReason(str, Enum):
    """Reason a cache entry was removed from the cache."""

    CAPACITY = "CAPACITY"
    EXPIRED = "EXPIRED"
    MANUAL_DELETE = "MANUAL_DELETE"
    CLEARED = "CLEARED"
