from enum import Enum


class QueryOperator(Enum):
    AND = "AND"
    OR = "OR"


class ScoringModel(Enum):
    BM25 = "BM25"
    TF_IDF = "TF_IDF"
