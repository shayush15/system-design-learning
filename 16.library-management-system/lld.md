# Library Management System — Low-Level Design (LLD)

## 1. 45-Minute LLD Interview Flow

1. **Clarify Scope (5 min):** `Book` vs. `BookItem` physical copies, `Member` tier limits, FIFO waitlist when all copies are loaned, `Decimal` overdue fine strategies, and multi-field catalog search.
2. **Core Entities & Invariants (10 min):** `Book`, `BookItem`, `Member`, `Loan`, `WaitlistReservation`. Key invariant: a `BookItem` has at most one active `Loan` or one active `READY_FOR_PICKUP` reservation.
3. **Class Diagram & Patterns (10 min):** Strategy (`FineCalculationStrategy` + `CappedFineDecorator`), Observer (`LibraryEventPublisher` snapshot-outside-lock), Repository/Index (`BookCatalog` inverted index).
4. **Implement Core Flows (15 min):** `checkout_book`, `return_book` (fine calculation + waitlist FIFO promotion), `reserve_book` (waitlist), `expire_holds`, `pay_fine`.
5. **Edge Cases & Concurrency Tests (5 min):** Concurrent checkout of last copy, member borrowing limit enforcement, hold expiry cascade to next waiter, `Decimal` rounding.

---

## 2. Core Entities, Enums & Invariants

- **Enums:**
  - `BookItemStatus`: `AVAILABLE`, `LOANED`, `RESERVED`, `LOST`, `DAMAGED`
  - `MemberTier`: `STANDARD` (3 books, 14 days), `PREMIUM` (5 books, 30 days)
  - `MemberStatus`: `ACTIVE`, `SUSPENDED`
  - `LoanStatus`: `ACTIVE`, `RETURNED`
  - `ReservationStatus`: `WAITING`, `READY_FOR_PICKUP`, `FULFILLED`, `EXPIRED`, `CANCELLED`
- **Invariants:**
  1. `len(member.active_loan_barcodes) <= member.max_books_limit`.
  2. A `BookItem` with `status == RESERVED` can ONLY be checked out by the member holding the matching `READY_FOR_PICKUP` reservation.
  3. Waitlist queue per ISBN is strictly FIFO (`collections.deque`).
  4. All monetary values (`unpaid_fines`, fines charged) use `Decimal` quantized to `0.01` (`ROUND_HALF_UP`).

---

## 3. UML Class Diagram

```mermaid
classDiagram
    class LibraryService {
        -catalog: BookCatalog
        -items: dict
        -members: dict
        -loans: dict
        -waitlists: dict
        -fine_strategy: FineCalculationStrategy
        -publisher: LibraryEventPublisher
        -clock: Callable
        +checkout_book(member_id, barcode) Loan
        +return_book(barcode) ReturnResult
        +join_waitlist(member_id, isbn) WaitlistReservation
        +expire_holds() int
        +pay_fine(member_id, amount) Decimal
    }

    class Book {
        +isbn: str
        +title: str
        +authors: tuple
        +subject: str
        +publication_year: int
    }

    class BookItem {
        +barcode: str
        +isbn: str
        +rack_location: str
        +status: BookItemStatus
        +reserved_for_member_id: str
        +lock: RLock
    }

    class Member {
        +member_id: str
        +name: str
        +tier: MemberTier
        +status: MemberStatus
        +unpaid_fines: Decimal
        +active_loans: set
        +lock: RLock
    }

    class FineCalculationStrategy {
        <<interface>>
        +calculate_fine(overdue_days: int) Decimal
    }

    class FlatDailyFineStrategy {
        -daily_rate: Decimal
        +calculate_fine(overdue_days: int) Decimal
    }

    class TieredProgressiveFineStrategy {
        +calculate_fine(overdue_days: int) Decimal
    }

    class CappedFineDecorator {
        -inner: FineCalculationStrategy
        -max_cap: Decimal
        +calculate_fine(overdue_days: int) Decimal
    }

    class BookCatalog {
        +add_book(book: Book)
        +search_by_title(query: str) list
        +search_by_author(query: str) list
        +search_by_isbn(isbn: str) Book
    }

    LibraryService --> BookCatalog
    LibraryService --> BookItem
    LibraryService --> Member
    LibraryService --> FineCalculationStrategy
    FineCalculationStrategy <|.. FlatDailyFineStrategy
    FineCalculationStrategy <|.. TieredProgressiveFineStrategy
    FineCalculationStrategy <|.. CappedFineDecorator
    BookItem --> Book
```

---

## 4. Design Patterns & Why

1. **Strategy + Decorator Pattern (`FineCalculationStrategy` + `CappedFineDecorator`):**
   - `FlatDailyFineStrategy` and `TieredProgressiveFineStrategy` encapsulate different overdue fee schedules, while `CappedFineDecorator` composes a maximum fine ceiling (e.g., `$25.00`) without duplicating cap logic inside every strategy.
2. **Observer Pattern (`LibraryEventPublisher`):**
   - Decouples circulation mutations from member notifications (`WAITLIST_READY`, `HOLD_EXPIRED`, `MEMBER_SUSPENDED`). Notifications are dispatched **after** releasing member and item locks.
3. **Catalog Index Separation (`BookCatalog`):**
   - Separates read-heavy inverted index search (title/author/subject/ISBN) from transactional circulation state (`BookItem`, `Loan`).

---

## 5. Runnable Code Layout

- `src/enums.py` — Domain enums
- `src/models.py` — `Book`, `BookItem`, `Member`, `Loan`, `WaitlistReservation`, `NotificationEvent`, domain exceptions
- `src/strategies.py` — `FineCalculationStrategy`, `FlatDailyFineStrategy`, `TieredProgressiveFineStrategy`, `CappedFineDecorator`
- `src/catalog.py` — `BookCatalog` inverted-index search
- `src/observers.py` — `LibraryEventPublisher`, `MemberNotificationObserver`
- `src/service.py` — `LibraryService`
- `src/main.py` — End-to-end simulation + `ThreadPoolExecutor` race test
- `src/test_library.py` — `unittest` suite

---

## 6. Concurrency Invariants, Edge Cases & Extensions

- **Deterministic Lock Ordering:** Every operation that touches both a `Member` and a `BookItem`/`ISBN` acquires locks in strict order: `member.lock` -> `isbn_lock` -> `item.lock`. `return_book` looks up the borrower's `member_id` first, or acquires `isbn_lock` -> `item.lock` and updates member fines via `member.lock`? Wait: to guarantee zero deadlocks, `return_book` can look up `loan.member_id` *before* acquiring `item.lock`, then lock in order `member.lock` -> `isbn_lock` -> `item.lock`! That way **every** method follows `member.lock -> isbn_lock -> item.lock`.
- **Edge Cases:**
  - Member tries to join waitlist when an `AVAILABLE` copy exists -> raises `CopyAvailableError` (prompting direct checkout).
  - Member tries to join waitlist twice for the same ISBN -> rejected as duplicate.
  - Hold expires while another member is waiting -> copy cascades directly to the next waiting member.
- **Extensions:** Add inter-branch transfer requests, digital e-book concurrent license pools, and renewal limits.
