# Online Stock Exchange — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class StockExchange {
        -dict~str, OrderBook~ _books
        +place_order(Order) list~Trade~
        +cancel_order(symbol, order_id) bool
    }
    class OrderBook {
        -list _bids
        -list _asks
        +submit(Order) list~Trade~
        +cancel(str order_id) bool
    }
    StockExchange *-- OrderBook : per symbol
```

## 2. Runnable Code Layout (`29.online-stock-exchange/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/order_book.py`](src/order_book.py), [`src/exchange.py`](src/exchange.py), [`src/main.py`](src/main.py), [`src/test_exchange.py`](src/test_exchange.py)
