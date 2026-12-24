# Shopping Cart — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class CartService {
        +add_item(cart_id, Product, int qty)
        +merge_carts(guest_id, user_id)
        +calculate_total(cart_id, PriceCalculator) Decimal
    }
    class PriceCalculator {
        <<interface>>
        +total(list~CartItem~) Decimal
    }
    PriceCalculator <|.. BasePriceCalculator
    PriceCalculator <|.. PercentDiscountDecorator : wraps
    PriceCalculator <|.. FlatCouponDecorator : wraps
```

## 2. Runnable Code Layout (`31.shopping-cart/src/`)
- [`src/models.py`](src/models.py), [`src/discounts.py`](src/discounts.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_cart.py`](src/test_cart.py)
