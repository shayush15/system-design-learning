import uuid
from dataclasses import dataclass, field


@dataclass(frozen=True)
class User:
    name: str
    email: str
    user_id: str = field(default_factory=lambda: f"usr_{uuid.uuid4().hex[:8]}")

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("User name must be non-empty")
        if "@" not in self.email:
            raise ValueError(f"Invalid email: {self.email}")
