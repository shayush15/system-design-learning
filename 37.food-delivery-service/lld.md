# Online Food Delivery Service — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class FoodDeliveryService {
        +place_order(customer_id, rest_id, items) DeliveryOrder
        +assign_nearest_courier(order_id) Courier
        +advance_status(order_id, OrderStatus)
    }
```

## 2. Runnable Code Layout (`37.food-delivery-service/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_food_delivery.py`](src/test_food_delivery.py)
