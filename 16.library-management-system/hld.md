# Library Management System — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions

Design a multi-branch **Library Management System (LMS)** supporting physical book circulation, catalog search, member borrowing quotas, FIFO reservation waitlists when all copies are checked out, and automated overdue fine calculation.

**Clarifying Questions & Answers:**
1. **Q: Do we track individual physical copies or only ISBN-level counts?**
   - **A:** Both. A `Book` represents catalog metadata (ISBN, title, authors), while a `BookItem` represents a specific barcoded physical copy (`AVAILABLE`, `LOANED`, `RESERVED`, `LOST`). Barcodes are scanned at self-checkout kiosks and return drops.
2. **Q: What happens when a member requests a book that has zero available copies?**
   - **A:** They join a per-ISBN **FIFO waitlist queue**. When any physical copy of that ISBN is returned, it transitions directly to `RESERVED` (not `AVAILABLE`) for the head-of-line member, with a pickup hold window (e.g., 48 hours) and an async notification.
3. **Q: How are borrowing limits and overdue fines structured?**
   - **A:** Tiered by membership (`STANDARD`: 5 books / 14 days; `PREMIUM`: 10 books / 30 days). Fines are computed in exact `Decimal` currency (e.g., `$0.50/day` or progressive tiers with a max cap), and unpaid fines above a threshold suspend borrowing privileges.
4. **Q: What scale are we targeting?**
   - **A:** A metropolitan library network (50 branches, 2M physical copies, 500K active members).

---

## 2. Back-of-the-Envelope Capacity Estimation

- **Catalog & Copies:**
  - `500K` unique ISBNs (`Book`), `2M` physical copies (`BookItem`), `500K` members.
- **Traffic:**
  - **Catalog Search & Availability Reads:** 100K DAU * 15 searches/day = `1.5M reads/day` -> **~18 QPS avg**, **~100 QPS peak**.
  - **Checkouts / Returns / Holds (Writes):** 50K circulation events/day -> **~0.6 QPS avg**, **~15 QPS peak** (Saturday afternoons).
- **Storage (5-Year Retention):**
  - `books` (500K * 500 B) = `250 MB`.
  - `book_items` (2M * 150 B) = `300 MB`.
  - `loans` (50K/day * 365 * 5 * 200 B) = `~18.2 GB`.
  - **Elasticsearch Catalog Index:** `~1 GB` (fits in RAM on a 2-node cluster).
- **Redis Cache RAM:**
  - Hot search queries + ISBN availability counters: `< 256 MB`.

---

## 3. Requirements

### Functional Requirements
1. **Catalog Search:** Search by title, author, ISBN, or subject with pagination and real-time available copy counts.
2. **Checkout & Return:** Enforce member status (`ACTIVE`), unpaid fine threshold, and tier borrowing limits; compute overdue fines on return.
3. **FIFO Waitlist & Hold Window:** Queue members when all copies of an ISBN are checked out; promote head-of-line on return and expire uncollected holds after 48 hours.
4. **Fine Settlement:** Support partial/full fine payments in `Decimal` and automatic reactivation of `SUSPENDED` members when balance clears.

### Non-Functional Requirements
- **Strict Copy Integrity:** A physical `BookItem` (`barcode`) can never be loaned to two members simultaneously.
- **Fairness:** Waitlist promotion must be strictly FIFO (`created_at`, `reservation_id` tie-breaker).
- **Search Latency:** `p99 < 100ms` for full-text title/author queries.
- **Auditability:** All loans, fines, and payments are persisted immutably.

---

## 4. High-Level Architecture

```mermaid
graph TD
    Client["Web / Mobile / Kiosk Client"] --> Gateway["API Gateway (Auth, Rate Limit)"]
    Gateway --> SearchSvc["Catalog Search Service"]
    Gateway --> CircSvc["Circulation & Hold Service"]

    SearchSvc --> ES["Elasticsearch (Title / Author / Subject)"]
    SearchSvc --> Redis["Redis (Availability Cache)"]

    CircSvc --> PG["Postgres Primary (ACID + Row Locks)"]
    CircSvc --> Outbox["Outbox Events Table"]

    HoldReaper["Hold & Overdue Worker (Cron)"] --> CircSvc
    Outbox --> CDC["Debezium CDC"]
    CDC --> Kafka["Kafka Event Bus"]

    Kafka --> NotifSvc["Email / SMS / Push Notifier"]
    Kafka --> SearchSync["ES & Redis Sync Consumer"]
    SearchSync --> ES
    SearchSync --> Redis
```

### End-to-End Flows
1. **Checkout Flow:** Kiosk scans `member_id` and `barcode`. `Circulation Service` locks the member row and `book_item` row, verifies `member.status == ACTIVE`, `active_loans < max_books_limit`, and `book_item.status == AVAILABLE` (or `RESERVED` for *this* member), creates a `Loan` row, and marks `BookItem` as `LOANED`.
2. **Return + Waitlist Promotion:** Kiosk scans `barcode`. Service closes the `Loan`, calculates any overdue `Decimal` fine, and checks `waitlist_reservations WHERE isbn = :isbn AND status = 'WAITING' ORDER BY created_at ASC LIMIT 1 FOR UPDATE`. If found, `BookItem` transitions to `RESERVED` (not `AVAILABLE`), the reservation becomes `READY_FOR_PICKUP` with `hold_expires_at = now + 48h`, and an `ItemReadyForPickup` event is written to the Outbox.

---

## 5. API Design

### Search Catalog (Cursor Pagination)
- `GET /v1/books/search?q=designing+data&field=title&cursor=eyJzY29yZSI6MS41fQ&limit=20`

### Checkout BookItem
- `POST /v1/loans/checkout`
- Headers: `Idempotency-Key: <uuid>`
```json
{
  "member_id": "mem_1042",
  "barcode": "BC-9780134190440-02"
}
```
- **201 Created:** `{ "loan_id": "loan_881", "due_date": "2026-02-01T23:59:59Z" }`
- **409 Conflict:** `BORROW_LIMIT_EXCEEDED` | `ITEM_NOT_AVAILABLE` | `MEMBER_SUSPENDED`

### Return BookItem
- `POST /v1/loans/return`
- Body: `{ "barcode": "BC-9780134190440-02" }`
- **200 OK:** `{ "loan_id": "loan_881", "overdue_days": 3, "fine_charged": "1.50", "assigned_to_waitlist": true }`

### Join Waitlist
- `POST /v1/reservations`
- Body: `{ "member_id": "mem_2099", "isbn": "9780134190440" }`

---

## 6. Database Schema & Indexes

```sql
CREATE TABLE books (
    isbn             VARCHAR(20) PRIMARY KEY,
    title            TEXT NOT NULL,
    authors          TEXT[] NOT NULL,
    subject          VARCHAR(128) NOT NULL,
    publication_year INT NOT NULL
);

CREATE TABLE book_items (
    barcode       VARCHAR(64) PRIMARY KEY,
    isbn          VARCHAR(20) NOT NULL REFERENCES books(isbn),
    branch_id     VARCHAR(32) NOT NULL,
    rack_location VARCHAR(32) NOT NULL,
    status        VARCHAR(16) NOT NULL CHECK (status IN ('AVAILABLE','LOANED','RESERVED','LOST'))
);

CREATE INDEX idx_book_items_isbn_available
    ON book_items (isbn, branch_id)
    WHERE status = 'AVAILABLE';

CREATE TABLE members (
    member_id    VARCHAR(32) PRIMARY KEY,
    name         VARCHAR(128) NOT NULL,
    tier         VARCHAR(16) NOT NULL,
    status       VARCHAR(16) NOT NULL,
    unpaid_fines NUMERIC(10, 2) NOT NULL DEFAULT 0.00
);

CREATE TABLE loans (
    loan_id     UUID PRIMARY KEY,
    barcode     VARCHAR(64) NOT NULL REFERENCES book_items(barcode),
    member_id   VARCHAR(32) NOT NULL REFERENCES members(member_id),
    borrowed_at TIMESTAMPTZ NOT NULL,
    due_date    TIMESTAMPTZ NOT NULL,
    returned_at TIMESTAMPTZ,
    status      VARCHAR(16) NOT NULL CHECK (status IN ('ACTIVE','RETURNED','OVERDUE'))
);

-- Enforce at most ONE active loan per physical copy at the DB level!
CREATE UNIQUE INDEX uq_active_loan_per_barcode
    ON loans (barcode)
    WHERE returned_at IS NULL;

CREATE TABLE waitlist_reservations (
    reservation_id  UUID PRIMARY KEY,
    isbn            VARCHAR(20) NOT NULL REFERENCES books(isbn),
    member_id       VARCHAR(32) NOT NULL REFERENCES members(member_id),
    assigned_barcode VARCHAR(64),
    status          VARCHAR(24) NOT NULL CHECK (status IN ('WAITING','READY_FOR_PICKUP','FULFILLED','EXPIRED','CANCELLED')),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    hold_expires_at TIMESTAMPTZ
);

CREATE INDEX idx_waitlist_fifo
    ON waitlist_reservations (isbn, created_at)
    WHERE status = 'WAITING';
```

---

## 7. Deep Dives & Failure Modes

1. **Preventing Double-Checkout of a Physical Copy:**
   - Beyond row-level `SELECT ... FOR UPDATE` on `book_items`, Postgres enforces `CREATE UNIQUE INDEX uq_active_loan_per_barcode ON loans (barcode) WHERE returned_at IS NULL`. Even if an application bug bypassed the status check, the database rejects a second active loan.
2. **Waitlist Hold Expiration & Cascade Promotion:**
   - If Member A does not pick up their `RESERVED` copy within 48 hours (`hold_expires_at < NOW()`), the `HoldReaper` worker expires Member A's reservation and immediately checks the FIFO queue for Member B. If Member B is waiting, the copy stays `RESERVED` and is reassigned to Member B; otherwise, it returns to `AVAILABLE`.
3. **Exact `Decimal` Fine Calculation & Suspension:**
   - Floating-point (`float`) arithmetic causes penny drift (`0.1 + 0.2 != 0.3`). All fine strategies use `NUMERIC(10, 2)` in Postgres and `Decimal` with `ROUND_HALF_UP` in Python.
   - If `unpaid_fines > $10.00`, `member.status` automatically transitions to `SUSPENDED` until fines are paid down.
4. **React Frontend Architecture (Catalog & Member Hold Queue):**
   - Catalog search uses debounced query params (`useSearchParams`) + React Query caching (`staleTime: 30s`).
   - Optimistic UI on `"Place Hold"` immediately shows `"Position #3 in queue"` and reconciles with the server response, rolling back on `409 Conflict` if a copy just became available for direct checkout.

---

## 8. Observability & Tradeoffs

### Key Metrics & Alerts
- `library.circulation.double_loan_attempts` (Counter — DB unique index violations).
- `library.waitlist.avg_wait_hours` (Histogram per ISBN — informs procurement to buy more copies).
- `library.holds.expired_unclaimed_rate` (Ratio — high rate suggests 48h pickup window is too short or SMS alerts are failing).

### Architectural Tradeoffs
| Decision | Chosen Approach | Alternative | Tradeoff |
| :--- | :--- | :--- | :--- |
| **Catalog vs. Circulation Store** | Elasticsearch (search) + Postgres (ACID loans) | Postgres `LIKE` / `pg_trgm` only | ES adds CDC sync lag (~1s), but handles fuzzy/multi-field relevance cleanly. |
| **Waitlist Granularity** | Per-ISBN FIFO queue | Per-`BookItem` barcode queue | Per-ISBN maximizes throughput—whichever copy is returned first fulfills the next member. |
| **Fine Storage** | `NUMERIC(10,2)` / `Decimal` | Integer cents or `float` | `Decimal` avoids float rounding bugs and keeps currency rates human-readable. |
