from dataclasses import dataclass, field


@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    body: str
    tags: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not self.doc_id.strip():
            raise ValueError("doc_id must be non-empty")


@dataclass(frozen=True)
class SearchResult:
    doc_id: str
    title: str
    score: float
    snippet: str
