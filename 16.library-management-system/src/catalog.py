from __future__ import annotations

from collections import defaultdict
import threading

from models import Book


class BookCatalog:
    """Thread-safe inverted index for searching books by title, author, subject, or ISBN."""

    def __init__(self) -> None:
        self._books_by_isbn: dict[str, Book] = {}
        self._title_index: dict[str, set[str]] = defaultdict(set)
        self._author_index: dict[str, set[str]] = defaultdict(set)
        self._subject_index: dict[str, set[str]] = defaultdict(set)
        self._lock = threading.RLock()

    def add_book(self, book: Book) -> None:
        with self._lock:
            self._books_by_isbn[book.isbn] = book
            for token in self._tokenize(book.title):
                self._title_index[token].add(book.isbn)
            for author in book.authors:
                for token in self._tokenize(author):
                    self._author_index[token].add(book.isbn)
            for token in self._tokenize(book.subject):
                self._subject_index[token].add(book.isbn)

    def search_by_isbn(self, isbn: str) -> Book | None:
        with self._lock:
            return self._books_by_isbn.get(isbn)

    def search_by_title(self, query: str) -> list[Book]:
        return self._search_index(self._title_index, query)

    def search_by_author(self, query: str) -> list[Book]:
        return self._search_index(self._author_index, query)

    def search_by_subject(self, query: str) -> list[Book]:
        return self._search_index(self._subject_index, query)

    def _search_index(self, index: dict[str, set[str]], query: str) -> list[Book]:
        tokens = self._tokenize(query)
        if not tokens:
            return []
        with self._lock:
            matched_isbns: set[str] | None = None
            for token in tokens:
                token_hits: set[str] = set()
                for indexed_token, isbns in index.items():
                    if token in indexed_token:
                        token_hits.update(isbns)
                if matched_isbns is None:
                    matched_isbns = token_hits
                else:
                    matched_isbns &= token_hits
            if not matched_isbns:
                return []
            return sorted(
                (self._books_by_isbn[isbn] for isbn in matched_isbns),
                key=lambda b: b.title,
            )

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return [tok.strip(".,:;!?()[]{}\"'").lower() for tok in text.split() if tok.strip()]
