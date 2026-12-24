# Movie Booking System — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class BookingService {
        +hold_seats(show_id, user_id, seat_ids, now) SeatHold
        +confirm_booking(hold_id, user_id, now) Booking
        +release_expired_holds(now) int
    }
    class ShowSeat {
        +str seat_id
        +SeatStatus status
        +Decimal price
    }
    BookingService o-- ShowSeat : locks & books
```

## 2. Runnable Code Layout (`33.movie-booking-system/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_movie_booking.py`](src/test_movie_booking.py)
