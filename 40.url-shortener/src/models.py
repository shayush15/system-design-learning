from dataclasses import dataclass
from datetime import datetime


@dataclass
class ShortUrl:
    short_code: str
    long_url: str
    created_at: datetime
    expires_at: datetime | None = None
    click_count: int = 0
