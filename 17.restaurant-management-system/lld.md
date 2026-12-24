# Restaurant Management System — Low-Level Design (LLD)

## 1. 45-Minute LLD Interview Flow
1. Clarify scope: tables, reservations, menu, order lifecycle, KDS notifications, billing/splitting.
2. Entities: `Table`, `Reservation`, `MenuItem`, `OrderItem`, `Order`, `KitchenDisplaySystem`, `BillingStrategy`, `RestaurantService`.
3. UML Class Diagram & State transitions (`PLACED → PREPARING → READY → SERVED → PAID` / `CANCELLED`).
4. Concurrency & edge cases: overlapping reservations, out-of-stock menu items, table release on payment.

---

## 2. UML Class Diagram

```mermaid
classDiagram
    direction LR
    class RestaurantService {
        -dict~str, Table~ _tables
        -dict~str, MenuItem~ _menu
        -dict~str, Order~ _orders
        -list~Reservation~ _reservations
        +reserve_table(...) Reservation
        +place_order(table_id, items) Order
        +advance_order(order_id, OrderStatus) Order
        +settle_bill(order_id, BillingStrategy, tip_pct) Decimal
    }
    class Order {
        +str order_id
        +str table_id
        +OrderStatus status
        +list~OrderItem~ items
    }
    class KitchenObserver {
        <<interface>>
        +on_order_event(Order)
    }
    class BillingStrategy {
        <<interface>>
        +calculate_total(Order, Decimal tip_pct) Decimal
    }
    RestaurantService o-- Order : manages
    RestaurantService --> KitchenObserver : notifies
    RestaurantService --> BillingStrategy : bills with
```

---

## 3. Runnable Code Layout (`17.restaurant-management-system/src/`)
- [`src/enums.py`](src/enums.py) — `TableStatus`, `OrderStatus`, `MenuCategory`, `ReservationStatus`
- [`src/models.py`](src/models.py) — `MenuItem`, `OrderItem`, `Table`, `Reservation`, `Order`
- [`src/observers.py`](src/observers.py) — `KitchenObserver`, `KitchenDisplaySystem`
- [`src/billing.py`](src/billing.py) — `StandardBillingStrategy`, `SplitEvenlyBillingStrategy`
- [`src/service.py`](src/service.py) — Thread-safe `RestaurantService`
- [`src/main.py`](src/main.py) & [`src/test_restaurant.py`](src/test_restaurant.py)
