import threading
import unittest
from concurrent.futures import wait
from broker import PubSubBroker, Subscriber


class CollectorSub(Subscriber):
    def __init__(self, should_fail: bool = False):
        self.received = []
        self.should_fail = should_fail
        self._lock = threading.Lock()

    def on_message(self, message):
        if self.should_fail:
            raise RuntimeError("boom")
        with self._lock:
            self.received.append(message.payload)


class TestPubSub(unittest.TestCase):
    def test_fanout_unsubscribe_and_dlq(self):
        broker = PubSubBroker(max_workers=4)
        s1 = CollectorSub()
        s2 = CollectorSub()
        bad = CollectorSub(should_fail=True)

        broker.subscribe("events", s1)
        broker.subscribe("events", s2)
        broker.subscribe("events", bad)

        wait(broker.publish("events", "hello"))
        self.assertEqual(s1.received, ["hello"])
        self.assertEqual(s2.received, ["hello"])
        self.assertEqual(len(broker.dlq), 1)

        broker.unsubscribe("events", s2)
        wait(broker.publish("events", "world"))
        self.assertEqual(s1.received, ["hello", "world"])
        self.assertEqual(s2.received, ["hello"])
        broker.shutdown()


if __name__ == "__main__":
    unittest.main()
