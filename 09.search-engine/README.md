# 09. Simple Search Engine

High-Level Design (HLD), Low-Level Design (LLD), and runnable, thread-safe Python code for an **Inverted Index Search Engine** supporting tokenization, stop-word filtering, **BM25 / TF-IDF scoring**, boolean `AND`/`OR` queries, and snippet highlighting.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (capacity math, document-partitioned sharding, scatter-gather query flow, CDC indexing pipeline, near-real-time segment merges, React search UX)
- [`lld.md`](lld.md) — Senior LLD guide (UML diagram, Inverted Index postings, Strategy scoring BM25 vs TF-IDF, `RLock` thread safety, edge cases)
- `src/` — Runnable, dependency-free Python 3.10+ implementation + tests:
  - [`enums.py`](src/enums.py) — `QueryOperator`, `ScoringModel`
  - [`models.py`](src/models.py) — `Document`, `SearchResult`
  - [`tokenizer.py`](src/tokenizer.py) — `Tokenizer` (lowercase, punctuation strip, stop-word removal, optional suffix normalization)
  - [`scoring.py`](src/scoring.py) — `ScoringStrategy` ABC, `BM25Scoring`, `TfIdfScoring`
  - [`index.py`](src/index.py) — Thread-safe `InvertedIndex` (add, update/delete tombstones, AND/OR postings, snippet builder)
  - [`main.py`](src/main.py) — End-to-end indexing & BM25 search simulation
  - [`test_search_engine.py`](src/test_search_engine.py) — `unittest` suite

## Run Locally
```bash
cd "09.search-engine/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
