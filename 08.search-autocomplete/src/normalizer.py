import re
import unicodedata
from enums import NormalizationMode


class QueryNormalizer:
    """Normalizes prefixes and indexed terms consistently."""

    _WHITESPACE_RE = re.compile(r"\s+")
    _NON_ALNUM_RE = re.compile(r"[^a-z0-9\s]")

    def normalize(self, text: str, mode: NormalizationMode = NormalizationMode.STANDARD) -> str:
        cleaned = unicodedata.normalize("NFKC", text or "").casefold().strip()
        if mode == NormalizationMode.STRICT_ALNUM:
            cleaned = self._NON_ALNUM_RE.sub(" ", cleaned)
        return self._WHITESPACE_RE.sub(" ", cleaned).strip()
