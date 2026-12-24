import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enums import PresenceStatus, ReceiptStatus


@dataclass
class ChatUser:
    name: str
    user_id: str = field(default_factory=lambda: f"usr_{uuid.uuid4().hex[:8]}")
    presence: PresenceStatus = PresenceStatus.OFFLINE


@dataclass
class ChatMessage:
    conversation_id: str
    sender_id: str
    text: str
    seq: int
    msg_id: str = field(default_factory=lambda: f"msg_{uuid.uuid4().hex[:8]}")
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    status: ReceiptStatus = ReceiptStatus.SENT
    delivered_to: set[str] = field(default_factory=set)
    read_by: set[str] = field(default_factory=set)


@dataclass
class Conversation:
    name: str
    members: set[str]
    conversation_id: str = field(default_factory=lambda: f"cnv_{uuid.uuid4().hex[:8]}")
    messages: list[ChatMessage] = field(default_factory=list)
    next_seq: int = 1
