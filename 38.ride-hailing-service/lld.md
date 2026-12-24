# Ride Hailing Service — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class RideHailingService {
        +request_ride(rider_id, pickup, dropoff, FareStrategy) Trip
        +start_trip(trip_id)
        +complete_trip(trip_id) Decimal
    }
    class FareStrategy {
        <<interface>>
        +calculate(distance_km, Decimal surge) Decimal
    }
```

## 2. Runnable Code Layout (`38.ride-hailing-service/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_ride_hailing.py`](src/test_ride_hailing.py)
