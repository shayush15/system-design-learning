from concurrent.futures import wait
from broker import PubSubBroker, Subscriber


class PrintSubscriber(Subscriber):
    def __init__(self, name: str):
        self.name = name

    def on_message(self, message):
        print(f"[{self.name}] received on {message.topic}: {message.payload}")


def run_demo() -> None:
    print("=== Pub-Sub System Simulation ===")
    broker = PubSubBroker(max_workers=4)
    broker.subscribe("orders", PrintSubscriber("EmailWorker"))
    broker.subscribe("orders", PrintSubscriber("AnalyticsWorker"))
    futures = broker.publish("orders", {"order_id": "ord_101", "total": "49.99"})
    wait(futures)
    broker.shutdown()


if __name__ == "__main__":
    run_demo()
