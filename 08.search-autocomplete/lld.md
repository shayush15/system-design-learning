# 08. Search Autocomplete System — Low-Level Design (LLD)

## 1. 45-Minute LLD Interview Flow

1. **Minutes 0–5 (Clarify API & Constraints):** Confirm `insert(term, freq)`, `increment_frequency(term, delta)`, `suggest(prefix, limit=10)`, normalization rules, tie-breaking (lexicographical on equal score), and thread-safety.
2. **Minutes 5–12 (Data Structure Selection):** Contrast DFS on Trie at query time (`O(L + subtree)`) vs **Precomputed Top-K per TrieNode** (`O(L)` lookup). Choose Top-K per node bounded by `max_k`.
3. **Minutes 12–25 (Core Implementation):** Design `TrieNode` (`children`, `is_terminal`, `frequency`, `top_k: list[tuple[int, str]]`) and `AutocompleteTrie` with `_update_top_k` propagation along the ancestor path.
4. **Minutes 25–35 (Fuzzy Fallback & Normalization):** Add `QueryNormalizer` (NFKC + lowercase + whitespace collapse) and bounded edit-distance-1 candidate generation when exact prefix yields `< limit` results.
5. **Minutes 35–45 (Concurrency & Edge Cases):** Add `RLock`, atomic `swap_trie(new_trie)` in `AutocompleteService`, empty/whitespace queries, and `ThreadPoolExecutor` stress tests.

---

## 2. Core Entities, Enums & Invariants

### Entities & Value Objects
- **`MatchType` (Enum):** `EXACT_PREFIX`, `FUZZY`.
- **`NormalizationMode` (Enum):** `STANDARD` (lowercase + NFKC + collapse spaces), `STRICT_ALNUM` (strip non-alphanumeric).
- **`Suggestion` (Frozen Dataclass):** `term: str`, `score: int`, `match_type: MatchType`.
- **`AutocompleteQuery` (Frozen Dataclass):** `raw_prefix: str`, `limit: int`, `enable_fuzzy: bool`.
- **`TrieStats` (Frozen Dataclass):** `term_count: int`, `node_count: int`, `max_cached_k: int`.

### Key Invariants
1. **Top-K Sorted & Bounded Invariant:** Every `TrieNode.top_k` contains at most `max_k` unique terms from its subtree, sorted descending by `score`, with ties broken ascending lexicographically (`(-score, term)`).
2. **Normalized Key Space:** All terms stored in the Trie are normalized via `QueryNormalizer`; raw casing/spacing variations map to the same canonical node.
3. **Bounded Fuzzy Fallback:** Fuzzy matching only runs when `enable_fuzzy=True`, `len(prefix) >= 3`, and exact prefix returns `< limit` results, avoiding noisy matches on 1–2 char prefixes.

---

## 3. UML Class Diagram

```mermaid
classDiagram
    class MatchType {
        <<enumeration>>
        EXACT_PREFIX
        FUZZY
    }

    class Suggestion {
        +term: str
        +score: int
        +match_type: MatchType
    }

    class QueryNormalizer {
        -_mode: NormalizationMode
        +normalize(text: str) str
    }

    class TrieNode {
        +children: dict~str, TrieNode~
        +is_terminal: bool
        +term: str | None
        +frequency: int
        +top_k: list~tuple~int, str~~
        +update_top_k(term: str, score: int, max_k: int) void
    }

    class AutocompleteTrie {
        -_root: TrieNode
        -_max_k: int
        -_term_count: int
        -_node_count: int
        -_lock: RLock
        +insert(term: str, frequency: int) void
        +increment_frequency(term: str, delta: int) int
        +search_prefix(prefix: str, limit: int, enable_fuzzy: bool) list~Suggestion~
        +stats() TrieStats
    }

    class AutocompleteService {
        -_trie: AutocompleteTrie
        -_normalizer: QueryNormalizer
        -_swap_lock: Lock
        +index_term(raw_term: str, frequency: int) void
        +record_selection(raw_term: str, delta: int) int
        +suggest(raw_prefix: str, limit: int, enable_fuzzy: bool) list~Suggestion~
        +swap_trie(new_trie: AutocompleteTrie) void
    }

    AutocompleteTrie *-- TrieNode : root & nodes
    AutocompleteTrie --> Suggestion : returns
    AutocompleteService --> AutocompleteTrie : delegates
    AutocompleteService --> QueryNormalizer : normalizes via
```

---

## 4. Design Patterns & Why

1. **Trie with Materialized Top-K Cache:**
   - *Why:* Trades a small, bounded memory overhead (`max_k` entries per node) for **O(L)** query time regardless of corpus size.
   - *Tradeoff:* Writes are `O(L * K log K)` because updating a term's frequency updates `top_k` on all `L` ancestor nodes. Since reads outnumber writes by 1000:1 in autocomplete, this is an ideal read-optimized tradeoff.
2. **Strategy Pattern (`QueryNormalizer`):**
   - *Why:* Encapsulates Unicode NFKC normalization, case-folding, and punctuation stripping behind a clean injectable component.
3. **Blue-Green Atomic Reference Swap (`swap_trie`):**
   - *Why:* Allows background batch rebuilds to construct a fresh `AutocompleteTrie` off the hot path and swap it into `AutocompleteService` without blocking readers.

---

## 5. Runnable Code Layout

```text
08.search-autocomplete/src/
├── enums.py                     # MatchType, NormalizationMode
├── models.py                    # Suggestion, AutocompleteQuery, TrieStats
├── normalizer.py                # QueryNormalizer (NFKC, case-fold, whitespace)
├── trie.py                      # TrieNode & AutocompleteTrie (Top-K + Fuzzy fallback)
├── service.py                   # AutocompleteService (DI + atomic snapshot swap)
├── main.py                      # End-to-end simulation
└── test_search_autocomplete.py  # Unit & ThreadPoolExecutor concurrency tests
```

---

## 6. Concurrency Invariants, Edge Cases & Extensions

- **Thread Safety:** `AutocompleteTrie` uses `threading.RLock` so concurrent `search_prefix` and `increment_frequency` calls never observe half-updated `top_k` lists.
- **Edge Cases Handled:**
  - Empty or whitespace-only prefix -> returns `[]` immediately (or could return global top-K if desired, configurable).
  - `limit <= 0` or `frequency < 0` -> raises `ValueError`.
  - Duplicate terms across exact + fuzzy fallback -> deduplicated by `term`, preferring `EXACT_PREFIX`.
  - Tie-breaking -> deterministic lexicographical order when two terms have identical frequency.
- **Extensions:**
  - **Radix / Patricia Compression:** Merge single-child non-terminal chains to cut node count by ~60%.
  - **Blocklist Filter:** Filter out offensive terms at index time or via a `set[str]` guard in `AutocompleteService`.
