import threading
from enums import MatchType
from models import Suggestion, TrieStats


class TrieNode:
    __slots__ = ("children", "is_end", "term", "frequency", "top_k")

    def __init__(self) -> None:
        self.children: dict[str, TrieNode] = {}
        self.is_end: bool = False
        self.term: str | None = None
        self.frequency: int = 0
        self.top_k: list[tuple[int, str]] = []  # sorted desc by frequency, asc by term


class AutocompleteTrie:
    """Thread-safe Trie with per-node Top-K cache for O(L) prefix autocomplete."""

    def __init__(self, cache_size: int = 10):
        if cache_size <= 0:
            raise ValueError("cache_size must be > 0")
        self._cache_size = cache_size
        self._root = TrieNode()
        self._lock = threading.RLock()
        self._total_terms = 0
        self._total_nodes = 1

    def _update_node_cache(self, node: TrieNode, term: str, freq: int) -> None:
        entries = [(f, t) for f, t in node.top_k if t != term]
        entries.append((freq, term))
        entries.sort(key=lambda item: (-item[0], item[1]))
        node.top_k = entries[: self._cache_size]

    def insert_or_increment(self, term: str, delta: int = 1) -> int:
        if not term:
            raise ValueError("term must be non-empty")
        if delta <= 0:
            raise ValueError("delta must be > 0")
        with self._lock:
            node = self._root
            path = [node]
            for ch in term:
                nxt = node.children.get(ch)
                if nxt is None:
                    nxt = TrieNode()
                    node.children[ch] = nxt
                    self._total_nodes += 1
                node = nxt
                path.append(node)
            if not node.is_end:
                node.is_end = True
                node.term = term
                self._total_terms += 1
            node.frequency += delta
            new_freq = node.frequency
            for ancestor in path:
                self._update_node_cache(ancestor, term, new_freq)
            return new_freq

    def _find_node(self, prefix: str) -> TrieNode | None:
        node = self._root
        for ch in prefix:
            node = node.children.get(ch)
            if node is None:
                return None
        return node

    def _edit_distance_1_variants(self, prefix: str) -> list[str]:
        alphabet = "abcdefghijklmnopqrstuvwxyz0123456789 "
        variants: set[str] = set()
        for i in range(len(prefix)):
            variants.add(prefix[:i] + prefix[i + 1 :])  # deletion
            for c in alphabet:
                variants.add(prefix[:i] + c + prefix[i + 1 :])  # substitution
        for i in range(len(prefix) - 1):
            variants.add(prefix[:i] + prefix[i + 1] + prefix[i] + prefix[i + 2 :])  # transposition
        for i in range(len(prefix) + 1):
            for c in alphabet:
                variants.add(prefix[:i] + c + prefix[i:])  # insertion
        variants.discard(prefix)
        return sorted(variants)

    def suggest(self, prefix: str, limit: int = 5, enable_fuzzy: bool = True) -> list[Suggestion]:
        if limit <= 0:
            raise ValueError("limit must be > 0")
        with self._lock:
            node = self._find_node(prefix)
            if node is not None and node.top_k:
                return [
                    Suggestion(term=term, frequency=freq, match_type=MatchType.EXACT_PREFIX)
                    for freq, term in node.top_k[:limit]
                ]
            if not enable_fuzzy or not prefix:
                return []

            best_by_term: dict[str, int] = {}
            for variant in self._edit_distance_1_variants(prefix):
                vnode = self._find_node(variant)
                if vnode is None:
                    continue
                for freq, term in vnode.top_k:
                    if freq > best_by_term.get(term, -1):
                        best_by_term[term] = freq
            ranked = sorted(best_by_term.items(), key=lambda item: (-item[1], item[0]))
            return [
                Suggestion(term=term, frequency=freq, match_type=MatchType.FUZZY)
                for term, freq in ranked[:limit]
            ]

    def stats(self) -> TrieStats:
        with self._lock:
            return TrieStats(
                total_terms=self._total_terms,
                total_nodes=self._total_nodes,
                cache_size_per_node=self._cache_size,
            )
