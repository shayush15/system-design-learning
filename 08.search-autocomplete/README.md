# 08. Search Autocomplete System (Typeahead)

High-Level Design (HLD), Low-Level Design (LLD), and runnable, thread-safe Python code for a **Search Autocomplete System** using a **Trie with per-node Top-K caching**, **query normalization**, **live frequency updates**, and **typo-tolerant fuzzy fallback**.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (capacity math, Trie + Top-K snapshot architecture, prefix sharding & hot prefixes, Lambda/Kappa trending updates, React debounce + `AbortController` + SWR UX)
- [`lld.md`](lld.md) — Senior LLD guide (45-min interview flow, UML diagram, TrieNode Top-K cache invariants, normalization & fuzzy edit-distance fallback, concurrency edge cases)
- `src/` — Runnable, dependency-free Python 3.10+ implementation + unit/concurrency tests:
  - [`enums.py`](src/enums.py) — `MatchType` (`EXACT_PREFIX`, `FUZZY`), `NormalizationMode`
  - [`models.py`](src/models.py) — `Suggestion`, `AutocompleteQuery`, `TrieStats`
  - [`normalizer.py`](src/normalizer.py) — `QueryNormalizer` (NFKC Unicode, case-folding, whitespace/punctuation collapse)
  - [`trie.py`](src/trie.py) — `TrieNode` & `AutocompleteTrie` (O(L) Top-K lookup, ancestor cache propagation, edit-distance-1 fuzzy fallback, `RLock`)
  - [`service.py`](src/service.py) — `AutocompleteService` (orchestrates normalization, query execution, feedback/frequency increments, atomic snapshot swap)
  - [`main.py`](src/main.py) — End-to-end simulation (corpus seeding, Top-K prefix queries, live trending shift, typo fallback)
  - [`test_search_autocomplete.py`](src/test_search_autocomplete.py) — `unittest` suite covering ranking, tie-breaking, normalization, fuzzy fallback, snapshot swap, and `ThreadPoolExecutor` concurrency

## Run Locally
```bash
cd "08.search-autocomplete/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
