# 33. Movie Booking System (BookMyShow)

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for a **Movie Ticket Booking System** with **Two-Phase Seat Locking** (10-min `LOCKED` hold with TTL expiry → `BOOKED` on payment), zero double-booking under concurrency, and seat categories (`REGULAR`, `PREMIUM`, `VIP`).

## Contents
- [`hld.md`](hld.md), [`lld.md`](lld.md), `src/` (`enums.py`, `models.py`, `service.py`, `main.py`, `test_movie_booking.py`)

## Run Locally
```bash
cd "33.movie-booking-system/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
