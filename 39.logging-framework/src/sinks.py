import json
import threading
from abc import ABC, abstractmethod
from models import LogRecord


class LogFormatter(ABC):
    @abstractmethod
    def format(self, record: LogRecord) -> str:
        pass


class JsonFormatter(LogFormatter):
    def format(self, record: LogRecord) -> str:
        payload = {
            "ts": record.timestamp.isoformat(),
            "level": record.level.name,
            "msg": record.message,
            **record.fields,
        }
        return json.dumps(payload, default=str)


class LogSink(ABC):
    @abstractmethod
    def write(self, line: str) -> None:
        pass


class MemorySink(LogSink):
    def __init__(self):
        self._lock = threading.Lock()
        self.lines: list[str] = []

    def write(self, line: str) -> None:
        with self._lock:
            self.lines.append(line)


class ConsoleSink(LogSink):
    def write(self, line: str) -> None:
        print(line)
