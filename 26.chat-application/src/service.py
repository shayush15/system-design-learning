import threading
from enums import PresenceStatus, ReceiptStatus
from models import ChatMessage, ChatUser, Conversation


class ChatService:
    def __init__(self):
        self._lock = threading.Lock()
        self._users: dict[str, ChatUser] = {}
        self._conversations: dict[str, Conversation] = {}

    def register_user(self, name: str) -> ChatUser:
        u = ChatUser(name=name)
        with self._lock:
            self._users[u.user_id] = u
        return u

    def set_presence(self, user_id: str, status: PresenceStatus) -> None:
        with self._lock:
            self._users[user_id].presence = status

    def create_conversation(self, name: str, member_ids: list[str]) -> Conversation:
        if len(member_ids) < 2:
            raise ValueError("Conversation requires at least 2 members")
        conv = Conversation(name=name, members=set(member_ids))
        with self._lock:
            self._conversations[conv.conversation_id] = conv
        return conv

    def send_message(self, sender_id: str, conv_id: str, text: str) -> ChatMessage:
        if not text.strip():
            raise ValueError("Message cannot be empty")
        with self._lock:
            conv = self._conversations[conv_id]
            if sender_id not in conv.members:
                raise PermissionError("Sender is not a member of this conversation")
            msg = ChatMessage(
                conversation_id=conv_id,
                sender_id=sender_id,
                text=text.strip(),
                seq=conv.next_seq,
            )
            conv.next_seq += 1
            # Auto-mark delivered for currently online recipients
            for mid in conv.members:
                if mid != sender_id and self._users[mid].presence == PresenceStatus.ONLINE:
                    msg.delivered_to.add(mid)
            if msg.delivered_to:
                msg.status = ReceiptStatus.DELIVERED
            conv.messages.append(msg)
            return msg

    def mark_read(self, user_id: str, conv_id: str, seq: int) -> None:
        with self._lock:
            conv = self._conversations[conv_id]
            for msg in conv.messages:
                if msg.seq <= seq and msg.sender_id != user_id:
                    msg.delivered_to.add(user_id)
                    msg.read_by.add(user_id)
                    msg.status = ReceiptStatus.READ

    def fetch_history(self, conv_id: str, after_seq: int = 0) -> list[ChatMessage]:
        with self._lock:
            conv = self._conversations[conv_id]
            return [m for m in conv.messages if m.seq > after_seq]
