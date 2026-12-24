# Amazon — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class AmazonCheckoutService {
        +place_order(user_id, items, idempotency_key) Order
    }
    class InventoryPort { <<interface>> }
    class PaymentPort { <<interface>> }
    AmazonCheckoutService --> InventoryPort : reserve/release
    AmazonCheckoutService --> PaymentPort : charge
```

## 2. Runnable Code Layout (`32.amazon/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_amazon.py`](src/test_amazon.py)
