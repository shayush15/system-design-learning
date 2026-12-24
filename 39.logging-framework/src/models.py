from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from enums import LogLevel


@dataclass(frozen=True)
class LogRecord:
    level: LogLevel
    message: str
    fields: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
