# 16. Library Management System

High-Level Design (HLD), Low-Level Design (LLD), and runnable, thread-safe Python code for a production-grade **Library Management System**.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (capacity estimates, architecture, REST API + idempotency, Postgres/Elasticsearch schema + partial indexes, waitlist FIFO promotion, overdue fine reconciliation, React catalog UX, tradeoffs, observability)
- [`lld.md`](lld.md) — Senior LLD guide (45-min flow, UML diagram, Strategy/Observer patterns, `Book` vs `BookItem` separation, lock ordering, invariants, edge cases)
- `src/` — Runnable, dependency-free Python 3.10+ implementation + unit/concurrency tests:
  - [`enums.py`](src/enums.py) — `BookItemStatus`, `MemberTier`, `MemberStatus`, `LoanStatus`, `ReservationStatus`
  - [`models.py`](src/models.py) — `Book`, `BookItem`, `Member`, `Loan`, `WaitlistReservation`, `NotificationEvent`, domain exceptions
  - [`strategies.py`](src/strategies.py) — `FineCalculationStrategy`, `FlatDailyFineStrategy`, `TieredProgressiveFineStrategy`, `CappedFineDecorator` (exact `Decimal` math)
  - [`catalog.py`](src/catalog.py) — `BookCatalog` with inverted index search by title, author, ISBN, and subject
  - [`observers.py`](src/observers.py) — `LibraryEventPublisher`, `MemberNotificationObserver`
  - [`service.py`](src/service.py) — `LibraryService` with borrowing limits, FIFO waitlist promotion on return, hold expiration, and fine settlement
  - [`main.py`](src/main.py) — End-to-end simulation + `ThreadPoolExecutor` last-copy race test
  - [`test_library.py`](src/test_library.py) — `unittest` suite covering search, limits, waitlist FIFO, Decimal fines, hold expiry, and concurrency

## Run Locally
```bash
cd "16.library-management-system/src"
python -B main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
