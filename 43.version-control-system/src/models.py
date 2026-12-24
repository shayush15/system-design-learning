from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(frozen=True)
class Commit:
    commit_id: str
    message: str
    author: str
    parent_id: str | None
    tree: dict[str, str]  # file_path -> blob_sha256
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
