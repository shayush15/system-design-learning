import json
import unittest
from enums import LogLevel
from logger import AsyncLogger
from sinks import MemorySink


class TestLogging(unittest.TestCase):
    def test_level_filtering_and_json_async_flush(self):
        sink = MemorySink()
        logger = AsyncLogger(min_level=LogLevel.WARN, sinks=[sink])
        self.assertFalse(logger.log(LogLevel.INFO, "skip me"))
        self.assertTrue(logger.log(LogLevel.ERROR, "db down", shard=3))
        logger.flush()
        logger.shutdown()

        self.assertEqual(len(sink.lines), 1)
        parsed = json.loads(sink.lines[0])
        self.assertEqual(parsed["level"], "ERROR")
        self.assertEqual(parsed["shard"], 3)


if __name__ == "__main__":
    unittest.main()
