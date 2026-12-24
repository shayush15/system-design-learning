# Logging Framework — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class AsyncLogger {
        -LogLevel _min_level
        -Queue _queue
        -list~LogSink~ _sinks
        +log(LogLevel, str msg, **fields)
        +flush()
    }
    class LogSink {
        <<interface>>
        +write(str formatted)
    }
    class LogFormatter {
        <<interface>>
        +format(LogRecord) str
    }
    AsyncLogger --> LogSink : dispatches
    AsyncLogger --> LogFormatter : formats
```

## 2. Runnable Code Layout (`39.logging-framework/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/sinks.py`](src/sinks.py), [`src/logger.py`](src/logger.py), [`src/main.py`](src/main.py), [`src/test_logging.py`](src/test_logging.py)
