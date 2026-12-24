from enum import Enum


class MatchType(str, Enum):
    """Indicates how an autocomplete suggestion matched the user's prefix."""

    EXACT_PREFIX = "EXACT_PREFIX"
    FUZZY = "FUZZY"


class NormalizationMode(str, Enum):
    """Controls how raw input strings are normalized prior to Trie lookup."""

    STANDARD = "STANDARD"
    STRICT_ALNUM = "STRICT_ALNUM"
