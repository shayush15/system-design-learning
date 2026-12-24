# Amazon Locker — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class LockerService {
        +deposit_package(Package, now) DepositTicket
        +pickup_package(compartment_id, otp, now) Package
        +expire_unclaimed(now) list~str~
    }
    class Compartment {
        +str compartment_id
        +LockerSize size
        +bool is_free
    }
    LockerService *-- Compartment : manages
```

## 2. Runnable Code Layout (`30.amazon-locker/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_locker.py`](src/test_locker.py)
