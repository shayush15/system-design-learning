from abc import ABC, abstractmethod
from models import NotificationMessage


class NotificationChannel(ABC):
    @abstractmethod
    def send(self, message: NotificationMessage) -> bool:
        pass


class EmailChannel(NotificationChannel):
    def __init__(self):
        self.sent: list[NotificationMessage] = []

    def send(self, message: NotificationMessage) -> bool:
        self.sent.append(message)
        return True


class SMSChannel(NotificationChannel):
    def __init__(self):
        self.sent: list[NotificationMessage] = []

    def send(self, message: NotificationMessage) -> bool:
        self.sent.append(message)
        return True


class PushChannel(NotificationChannel):
    def __init__(self):
        self.sent: list[NotificationMessage] = []

    def send(self, message: NotificationMessage) -> bool:
        self.sent.append(message)
        return True


class RetryChannelDecorator(NotificationChannel):
    """Decorator Pattern: retries transient channel failures up to max_attempts."""

    def __init__(self, wrapped: NotificationChannel, max_attempts: int = 3):
        self._wrapped = wrapped
        self._max_attempts = max_attempts

    def send(self, message: NotificationMessage) -> bool:
        for _ in range(self._max_attempts):
            try:
                if self._wrapped.send(message):
                    return True
            except Exception:
                continue
        return False
