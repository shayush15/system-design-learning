import threading
from channels import NotificationChannel
from enums import ChannelType, DeliveryStatus, Priority
from models import NotificationMessage


class NotificationService:
    def __init__(self, channels: dict[ChannelType, NotificationChannel]):
        self._lock = threading.Lock()
        self._channels = dict(channels)
        self._opt_outs: dict[str, set[ChannelType]] = {}
        self._sent_keys: set[str] = set()
        self.dlq: list[NotificationMessage] = []

    def opt_out(self, user_id: str, channel: ChannelType) -> None:
        with self._lock:
            self._opt_outs.setdefault(user_id, set()).add(channel)

    def send(self, message: NotificationMessage) -> DeliveryStatus:
        with self._lock:
            if message.idempotency_key in self._sent_keys:
                return DeliveryStatus.DEDUPLICATED
            # Critical OTP/security messages bypass marketing opt-out
            if message.priority != Priority.CRITICAL and message.channel in self._opt_outs.get(message.user_id, set()):
                return DeliveryStatus.SKIPPED_OPT_OUT
            channel = self._channels.get(message.channel)
            if not channel:
                raise ValueError(f"Unsupported channel: {message.channel}")
            self._sent_keys.add(message.idempotency_key)

        if channel.send(message):
            return DeliveryStatus.SENT

        with self._lock:
            self.dlq.append(message)
            return DeliveryStatus.FAILED_DLQ
