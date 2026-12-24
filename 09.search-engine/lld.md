# Simple Search Engine — Low-Level Design (LLD)

## 1. 45-Minute LLD Interview Flow
1. Clarify requirements (ranking model, AND/OR, updates/deletes, snippet generation, thread safety).
2. Entities: `Document`, `SearchResult`, `Tokenizer`, `ScoringStrategy` (`BM25Scoring`, `TfIdfScoring`), `InvertedIndex`.
3. UML Class Diagram & Strategy Pattern.
4. Edge cases: re-indexing same `doc_id`, deleting docs, empty/stopword-only queries, zero-division in BM25.

---

## 2. UML Class Diagram

```mermaid
classDiagram
    direction LR
    class InvertedIndex {
        -dict~str, Document~ _docs
        -dict~str, dict~str, int~~ _postings
        -Tokenizer _tokenizer
        -ScoringStrategy _scorer
        +index_document(Document)
        +delete_document(str doc_id) bool
        +search(str query, QueryOperator, int limit) list~SearchResult~
    }
    class Tokenizer {
        -set~str~ _stop_words
        +tokenize(str text) list~str~
    }
    class ScoringStrategy {
        <<interface>>
        +score(tf, df, doc_len, avg_doc_len, total_docs) float
    }
    class BM25Scoring
    class TfIdfScoring
    InvertedIndex --> Tokenizer : uses
    InvertedIndex --> ScoringStrategy : ranks with
    ScoringStrategy <|.. BM25Scoring
    ScoringStrategy <|.. TfIdfScoring
```

---

## 3. Runnable Code Layout (`09.search-engine/src/`)
- [`src/enums.py`](src/enums.py) — `QueryOperator`, `ScoringModel`
- [`src/models.py`](src/models.py) — `Document`, `SearchResult`
- [`src/tokenizer.py`](src/tokenizer.py) — `Tokenizer`
- [`src/scoring.py`](src/scoring.py) — `BM25Scoring`, `TfIdfScoring`
- [`src/index.py`](src/index.py) — Thread-safe `InvertedIndex`
- [`src/main.py`](src/main.py) & [`src/test_search_engine.py`](src/test_search_engine.py)
