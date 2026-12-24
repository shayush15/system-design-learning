# Payment Gateway — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class PaymentGatewayService {
        -dict~str, PaymentTransaction~ _txs
        -dict~str, str~ _idempotency_index
        -list~LedgerEntry~ _ledger
        +charge(merchant_id, amount, currency, idempotency_key) PaymentTransaction
        +refund(tx_id, amount) PaymentTransaction
    }
    class PSPAdapter {
        <<interface>>
        +execute_charge(Decimal, str currency, str key) bool
    }
    PaymentGatewayService --> PSPAdapter : routes via
```

## 2. Runnable Code Layout (`28.payment-gateway/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/providers.py`](src/providers.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_payment_gateway.py`](src/test_payment_gateway.py)
