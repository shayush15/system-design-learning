import threading
from enums import NormalizationMode
from models import AutocompleteQuery, Suggestion, TrieStats
from normalizer import QueryNormalizer
from trie import AutocompleteTrie


class AutocompleteService:
    """Orchestrates query normalization, Trie Top-K lookup, feedback updates, and atomic snapshot swaps."""

    def __init__(
        self,
        cache_size: int = 10,
        normalizer: QueryNormalizer | None = None,
    ):
        self._cache_size = cache_size
        self._normalizer = normalizer or QueryNormalizer()
        self._trie = AutocompleteTrie(cache_size=cache_size)
        self._swap_lock = threading.Lock()

    def record_query(
        self,
        raw_term: str,
        count: int = 1,
        mode: NormalizationMode = NormalizationMode.STANDARD,
    ) -> int:
        normalized = self._normalizer.normalize(raw_term, mode)
        if not normalized:
            raise ValueError("Normalized term cannot be empty")
        with self._swap_lock:
            return self._trie.insert_or_increment(normalized, delta=count)

    def seed_corpus(self, entries: dict[str, int], mode: NormalizationMode = NormalizationMode.STANDARD) -> None:
        for term, freq in entries.items():
            self.record_query(term, count=freq, mode=mode)

    def suggest(self, query: AutocompleteQuery) -> list[Suggestion]:
        normalized = self._normalizer.normalize(query.raw_prefix, query.mode)
        with self._swap_lock:
            trie = self._trie
        return trie.suggest(normalized, limit=query.limit, enable_fuzzy=query.enable_fuzzy_fallback)

    def rebuild_snapshot(
        self,
        entries: dict[str, int],
        mode: NormalizationMode = NormalizationMode.STANDARD,
    ) -> TrieStats:
        """Builds a fresh Trie off the read path, then swaps atomically (zero reader stall)."""
        fresh = AutocompleteTrie(cache_size=self._cache_size)
        for raw_term, freq in entries.items():
            norm = self._normalizer.normalize(raw_term, mode)
            if norm and freq > 0:
                fresh.insert_or_increment(norm, delta=freq)
        with self._swap_lock:
            self._trie = fresh
            return self._trie.stats()

    def stats(self) -> TrieStats:
        with self._swap_lock:
            return self._trie.stats()
