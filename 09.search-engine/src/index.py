import threading
from collections import Counter, defaultdict
from enums import QueryOperator
from models import Document, SearchResult
from scoring import BM25Scoring, ScoringStrategy
from tokenizer import Tokenizer


class InvertedIndex:
    """Thread-safe in-memory inverted index supporting upsert, delete, AND/OR, and BM25/TF-IDF."""

    def __init__(
        self,
        tokenizer: Tokenizer | None = None,
        scorer: ScoringStrategy | None = None,
    ):
        self._tokenizer = tokenizer or Tokenizer()
        self._scorer = scorer or BM25Scoring()
        self._lock = threading.RLock()
        self._docs: dict[str, Document] = {}
        self._doc_tokens: dict[str, list[str]] = {}
        self._postings: dict[str, dict[str, int]] = defaultdict(dict)  # term -> {doc_id: tf}

    def index_document(self, doc: Document) -> None:
        # Weight title terms 2x by including title tokens twice
        tokens = self._tokenizer.tokenize(f"{doc.title} {doc.title} {doc.body}")
        counts = Counter(tokens)
        with self._lock:
            if doc.doc_id in self._docs:
                self.delete_document(doc.doc_id)
            self._docs[doc.doc_id] = doc
            self._doc_tokens[doc.doc_id] = tokens
            for term, tf in counts.items():
                self._postings[term][doc.doc_id] = tf

    def delete_document(self, doc_id: str) -> bool:
        with self._lock:
            if doc_id not in self._docs:
                return False
            self._docs.pop(doc_id)
            old_tokens = self._doc_tokens.pop(doc_id, [])
            for term in set(old_tokens):
                posting = self._postings.get(term)
                if posting:
                    posting.pop(doc_id, None)
                    if not posting:
                        self._postings.pop(term, None)
            return True

    def _build_snippet(self, body: str, query_terms: list[str], max_len: int = 120) -> str:
        lower = body.lower()
        idx = -1
        for term in query_terms:
            pos = lower.find(term)
            if pos != -1 and (idx == -1 or pos < idx):
                idx = pos
        if idx == -1:
            return body[:max_len] + ("..." if len(body) > max_len else "")
        start = max(0, idx - 30)
        end = min(len(body), start + max_len)
        prefix = "..." if start > 0 else ""
        suffix = "..." if end < len(body) else ""
        return f"{prefix}{body[start:end]}{suffix}"

    def search(
        self,
        query: str,
        operator: QueryOperator = QueryOperator.AND,
        limit: int = 10,
    ) -> list[SearchResult]:
        if limit <= 0:
            raise ValueError("limit must be > 0")
        terms = list(dict.fromkeys(self._tokenizer.tokenize(query)))
        if not terms:
            return []

        with self._lock:
            total_docs = len(self._docs)
            if total_docs == 0:
                return []
            avg_len = sum(len(toks) for toks in self._doc_tokens.values()) / total_docs

            posting_sets = [set(self._postings.get(t, {}).keys()) for t in terms]
            if operator == QueryOperator.AND:
                candidate_ids = set.intersection(*posting_sets) if posting_sets else set()
            else:
                candidate_ids = set.union(*posting_sets) if posting_sets else set()

            scored: list[SearchResult] = []
            for doc_id in candidate_ids:
                doc = self._docs[doc_id]
                doc_len = len(self._doc_tokens[doc_id])
                score = 0.0
                for term in terms:
                    posting = self._postings.get(term, {})
                    tf = posting.get(doc_id, 0)
                    if tf > 0:
                        score += self._scorer.score_term(tf, len(posting), doc_len, avg_len, total_docs)
                scored.append(
                    SearchResult(
                        doc_id=doc_id,
                        title=doc.title,
                        score=round(score, 4),
                        snippet=self._build_snippet(doc.body, terms),
                    )
                )
            scored.sort(key=lambda r: (-r.score, r.doc_id))
            return scored[:limit]
