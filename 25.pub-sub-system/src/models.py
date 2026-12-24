import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class Message:
    topic: str
    payload: Any
    message_id: str = field(default_factory=lambda: f"msg_{uuid.uuid4().hex[:8]}")
    published_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
