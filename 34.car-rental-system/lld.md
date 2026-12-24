# Car Rental System — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class CarRentalService {
        +search_available(VehicleType, start, end) list~Vehicle~
        +reserve(user_id, vehicle_id, start, end) Reservation
        +complete_rental(res_id) Decimal
    }
```

## 2. Runnable Code Layout (`34.car-rental-system/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_car_rental.py`](src/test_car_rental.py)
