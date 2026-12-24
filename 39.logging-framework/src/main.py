from enums import LogLevel
from logger import AsyncLogger
from sinks import ConsoleSink


def run_demo() -> None:
    print("=== Structured Async Logger Simulation ===")
    logger = AsyncLogger(min_level=LogLevel.INFO, sinks=[ConsoleSink()])
    logger.log(LogLevel.DEBUG, "Ignored debug message")
    logger.log(LogLevel.INFO, "User logged in", user_id="u_42", trace_id="tr_99")
    logger.log(LogLevel.ERROR, "Payment timeout", order_id="ord_7")
    logger.flush()
    logger.shutdown()


if __name__ == "__main__":
    run_demo()
