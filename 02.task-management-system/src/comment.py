import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from user import User


@dataclass(frozen=True)
class Comment:
    message: str
    author: User
    comment_id: str = field(default_factory=lambda: f"cmt_{uuid.uuid4().hex[:8]}")
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        if not self.message.strip():
            raise ValueError("Comment message cannot be empty")
