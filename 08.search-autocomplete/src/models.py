from dataclasses import dataclass
from enums import MatchType, NormalizationMode


@dataclass(frozen=True)
class Suggestion:
    term: str
    frequency: int
    match_type: MatchType = MatchType.EXACT_PREFIX


@dataclass(frozen=True)
class AutocompleteQuery:
    raw_prefix: str
    limit: int = 5
    mode: NormalizationMode = NormalizationMode.STANDARD
    enable_fuzzy_fallback: bool = True

    def __post_init__(self) -> None:
        if self.limit <= 0:
            raise ValueError("limit must be > 0")


@dataclass(frozen=True)
class TrieStats:
    total_terms: int
    total_nodes: int
    cache_size_per_node: int
