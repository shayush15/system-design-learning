import uuid
from dataclasses import dataclass, field
from enums import ChannelType, Priority


@dataclass(frozen=True)
class NotificationMessage:
    user_id: str
    recipient: str
    channel: ChannelType
    subject: str
    body: str
    priority: Priority = Priority.NORMAL
    idempotency_key: str = field(default_factory=lambda: f"ntf_{uuid.uuid4().hex[:10]}")
