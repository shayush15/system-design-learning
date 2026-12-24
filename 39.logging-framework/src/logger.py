import queue
import threading
from enums import LogLevel
from models import LogRecord
from sinks import JsonFormatter, LogFormatter, LogSink


class AsyncLogger:
    """Non-blocking producer-consumer structured logger with level filtering."""

    def __init__(
        self,
        min_level: LogLevel = LogLevel.INFO,
        sinks: list[LogSink] | None = None,
        formatter: LogFormatter | None = None,
        max_queue_size: int = 1024,
    ):
        self._min_level = min_level
        self._sinks = list(sinks or [])
        self._formatter = formatter or JsonFormatter()
        self._queue: queue.Queue[LogRecord | None] = queue.Queue(maxsize=max_queue_size)
        self.dropped_count = 0
        self._worker = threading.Thread(target=self._run, daemon=True)
        self._worker.start()

    def _run(self) -> None:
        while True:
            record = self._queue.get()
            if record is None:
                self._queue.task_done()
                break
            line = self._formatter.format(record)
            for sink in self._sinks:
                sink.write(line)
            self._queue.task_done()

    def log(self, level: LogLevel, message: str, **fields) -> bool:
        if level < self._min_level:
            return False
        try:
            self._queue.put_nowait(LogRecord(level=level, message=message, fields=fields))
            return True
        except queue.Full:
            self.dropped_count += 1
            return False

    def flush(self) -> None:
        self._queue.join()

    def shutdown(self) -> None:
        self._queue.put(None)
        self._worker.join(timeout=2.0)
