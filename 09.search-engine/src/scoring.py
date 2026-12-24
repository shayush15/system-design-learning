import math
from abc import ABC, abstractmethod


class ScoringStrategy(ABC):
    @abstractmethod
    def score_term(
        self,
        term_freq: int,
        doc_freq: int,
        doc_len: int,
        avg_doc_len: float,
        total_docs: int,
    ) -> float:
        pass


class BM25Scoring(ScoringStrategy):
    """Okapi BM25 ranking with term-frequency saturation & document-length normalization."""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b

    def score_term(
        self,
        term_freq: int,
        doc_freq: int,
        doc_len: int,
        avg_doc_len: float,
        total_docs: int,
    ) -> float:
        if term_freq <= 0 or doc_freq <= 0 or total_docs <= 0:
            return 0.0
        idf = math.log(((total_docs - doc_freq + 0.5) / (doc_freq + 0.5)) + 1.0)
        norm_len = doc_len / max(1e-9, avg_doc_len)
        denom = term_freq + self.k1 * (1.0 - self.b + self.b * norm_len)
        return idf * ((term_freq * (self.k1 + 1.0)) / denom)


class TfIdfScoring(ScoringStrategy):
    def score_term(
        self,
        term_freq: int,
        doc_freq: int,
        doc_len: int,
        avg_doc_len: float,
        total_docs: int,
    ) -> float:
        if term_freq <= 0 or doc_freq <= 0 or total_docs <= 0:
            return 0.0
        tf = 1.0 + math.log(term_freq)
        idf = math.log((1.0 + total_docs) / (1.0 + doc_freq)) + 1.0
        return tf * idf
