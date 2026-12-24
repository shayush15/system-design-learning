import threading
from abc import ABC, abstractmethod
from concurrent.futures import Future, ThreadPoolExecutor
from models import Message


class Subscriber(ABC):
    @abstractmethod
    def on_message(self, message: Message) -> None:
        pass


class PubSubBroker:
    """Thread-safe Topic Pub-Sub Broker with async ThreadPool fan-out & DLQ capture."""

    def __init__(self, max_workers: int = 4):
        self._lock = threading.Lock()
        self._topics: dict[str, list[Subscriber]] = {}
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        self.dlq: list[tuple[Message, str]] = []

    def create_topic(self, topic: str) -> None:
        with self._lock:
            self._topics.setdefault(topic, [])

    def subscribe(self, topic: str, subscriber: Subscriber) -> None:
        with self._lock:
            subs = self._topics.setdefault(topic, [])
            if subscriber not in subs:
                subs.append(subscriber)

    def unsubscribe(self, topic: str, subscriber: Subscriber) -> None:
        with self._lock:
            if topic in self._topics:
                self._topics[topic] = [s for s in self._topics[topic] if s is not subscriber]

    def _deliver(self, sub: Subscriber, msg: Message) -> None:
        try:
            sub.on_message(msg)
        except Exception as exc:
            with self._lock:
                self.dlq.append((msg, str(exc)))

    def publish(self, topic: str, payload) -> list[Future]:
        msg = Message(topic=topic, payload=payload)
        with self._lock:
            subs = list(self._topics.get(topic, []))
        return [self._executor.submit(self._deliver, sub, msg) for sub in subs]

    def shutdown(self) -> None:
        self._executor.shutdown(wait=True)
