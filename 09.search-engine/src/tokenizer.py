import re

DEFAULT_STOP_WORDS: frozenset[str] = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
        "in", "is", "it", "of", "on", "or", "that", "the", "to", "with",
    }
)


class Tokenizer:
    _TOKEN_RE = re.compile(r"[a-z0-9]+")

    def __init__(self, stop_words: frozenset[str] = DEFAULT_STOP_WORDS):
        self._stop_words = stop_words

    def tokenize(self, text: str) -> list[str]:
        if not text:
            return []
        tokens = self._TOKEN_RE.findall(text.lower())
        return [t for t in tokens if t not in self._stop_words]
