import threading
from datetime import datetime, timedelta, timezone
from encoder import encode_base62
from models import ShortUrl


class UrlShortenerService:
    def __init__(self, start_counter: int = 100_000):
        self._lock = threading.Lock()
        self._counter = start_counter
        self._urls: dict[str, ShortUrl] = {}

    def shorten(
        self,
        long_url: str,
        custom_alias: str | None = None,
        ttl_seconds: int | None = None,
        now: datetime | None = None,
    ) -> ShortUrl:
        if not long_url.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        ts = now or datetime.now(timezone.utc)
        expires = ts + timedelta(seconds=ttl_seconds) if ttl_seconds else None

        with self._lock:
            if custom_alias:
                code = custom_alias.strip()
                if not code or code in self._urls:
                    raise ValueError(f"Alias unavailable: {custom_alias}")
            else:
                self._counter += 1
                code = encode_base62(self._counter)
            record = ShortUrl(short_code=code, long_url=long_url, created_at=ts, expires_at=expires)
            self._urls[code] = record
            return record

    def resolve(self, short_code: str, now: datetime | None = None) -> str:
        ts = now or datetime.now(timezone.utc)
        with self._lock:
            record = self._urls.get(short_code)
            if not record:
                raise KeyError(f"Unknown short code: {short_code}")
            if record.expires_at and ts > record.expires_at:
                raise TimeoutError("Short URL has expired")
            record.click_count += 1
            return record.long_url

    def get_clicks(self, short_code: str) -> int:
        with self._lock:
            return self._urls[short_code].click_count
