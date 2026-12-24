import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enums import PostVisibility


@dataclass
class User:
    name: str
    user_id: str = field(default_factory=lambda: f"usr_{uuid.uuid4().hex[:8]}")
    following: set[str] = field(default_factory=set)
    followers: set[str] = field(default_factory=set)
    blocked: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class Comment:
    author_id: str
    text: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class Post:
    author_id: str
    content: str
    visibility: PostVisibility = PostVisibility.PUBLIC
    post_id: str = field(default_factory=lambda: f"pst_{uuid.uuid4().hex[:8]}")
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    likes: set[str] = field(default_factory=set)
    comments: list[Comment] = field(default_factory=list)
