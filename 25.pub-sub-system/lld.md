# Pub-Sub System — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class PubSubBroker {
        -dict~str, Topic~ _topics
        -ThreadPoolExecutor _executor
        +create_topic(str)
        +subscribe(str topic, Subscriber)
        +publish(str topic, payload) list~Future~
    }
    class Subscriber {
        <<interface>>
        +on_message(Message)
    }
    PubSubBroker o-- Subscriber : dispatches async
```

## 2. Runnable Code Layout (`25.pub-sub-system/src/`)
- [`src/models.py`](src/models.py), [`src/broker.py`](src/broker.py), [`src/main.py`](src/main.py), [`src/test_pubsub.py`](src/test_pubsub.py)
