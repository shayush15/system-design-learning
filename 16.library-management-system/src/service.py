from __future__ import annotations

from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
import threading
from typing import Callable
import uuid

from catalog import BookCatalog
from enums import BookItemStatus, LoanStatus, MemberStatus, ReservationStatus
from models import (
    Book,
    BookItem,
    BookItemUnavailableError,
    BookNotFoundError,
    BorrowLimitExceededError,
    CopyAvailableError,
    DuplicateWaitlistError,
    LibraryError,
    Loan,
    Member,
    MemberNotFoundError,
    MemberSuspendedError,
    NotificationEvent,
    ReturnResult,
    WaitlistReservation,
)
from observers import LibraryEventPublisher
from strategies import FineCalculationStrategy, FlatDailyFineStrategy

PENNY = Decimal("0.01")


class LibraryService:
    """Thread-safe circulation, waitlist, search, and fine management service."""

    def __init__(
        self,
        catalog: BookCatalog | None = None,
        fine_strategy: FineCalculationStrategy | None = None,
        publisher: LibraryEventPublisher | None = None,
        clock: Callable[[], datetime] | None = None,
        hold_hours: int = 48,
        suspension_fine_threshold: Decimal = Decimal("10.00"),
    ) -> None:
        self.catalog = catalog or BookCatalog()
        self._fine_strategy = fine_strategy or FlatDailyFineStrategy(Decimal("0.50"))
        self._publisher = publisher or LibraryEventPublisher()
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._hold_hours = hold_hours
        self._suspension_threshold = suspension_fine_threshold

        self._items_by_barcode: dict[str, BookItem] = {}
        self._barcodes_by_isbn: dict[str, list[str]] = defaultdict(list)
        self._members: dict[str, Member] = {}
        self._loans: dict[str, Loan] = {}
        self._active_loan_by_barcode: dict[str, Loan] = {}
        self._waitlists: dict[str, deque[WaitlistReservation]] = defaultdict(deque)
        self._active_holds_by_isbn: dict[str, list[WaitlistReservation]] = defaultdict(list)
        self._isbn_locks: dict[str, threading.RLock] = defaultdict(threading.RLock)

        self._registry_lock = threading.RLock()

    def add_book_copy(self, book: Book, barcode: str, rack_location: str) -> BookItem:
        self.catalog.add_book(book)
        item = BookItem(barcode=barcode, isbn=book.isbn, rack_location=rack_location)
        with self._registry_lock:
            if barcode in self._items_by_barcode:
                raise LibraryError(f"Duplicate barcode: {barcode}")
            self._items_by_barcode[barcode] = item
            self._barcodes_by_isbn[book.isbn].append(barcode)
        return item

    def register_member(self, member: Member) -> None:
        with self._registry_lock:
            if member.member_id in self._members:
                raise LibraryError(f"Duplicate member_id: {member.member_id}")
            self._members[member.member_id] = member

    def checkout_book(self, member_id: str, barcode: str) -> Loan:
        member = self._get_member_or_raise(member_id)
        item = self._get_item_or_raise(barcode)
        isbn_lock = self._get_isbn_lock(item.isbn)
        now = self._clock()

        with member.lock:
            with isbn_lock:
                with item.lock:
                    if member.status != MemberStatus.ACTIVE:
                        raise MemberSuspendedError(
                            f"Member {member_id} is {member.status.value} "
                            f"(unpaid_fines={member.unpaid_fines})"
                        )
                    if len(member.active_loan_barcodes) >= member.max_books_limit:
                        raise BorrowLimitExceededError(
                            f"Member {member_id} reached limit of {member.max_books_limit} books"
                        )

                    if item.status == BookItemStatus.AVAILABLE:
                        pass
                    elif (
                        item.status == BookItemStatus.RESERVED
                        and item.reserved_for_member_id == member_id
                    ):
                        # Fulfill the matching READY_FOR_PICKUP hold
                        for hold in self._active_holds_by_isbn[item.isbn]:
                            if (
                                hold.member_id == member_id
                                and hold.assigned_barcode == barcode
                                and hold.status == ReservationStatus.READY_FOR_PICKUP
                            ):
                                hold.status = ReservationStatus.FULFILLED
                                break
                        item.reserved_for_member_id = None
                    else:
                        raise BookItemUnavailableError(
                            f"BookItem {barcode} is {item.status.value}"
                        )

                    item.status = BookItemStatus.LOANED
                    member.active_loan_barcodes.add(barcode)
                    loan = Loan(
                        loan_id=f"loan_{uuid.uuid4().hex[:12]}",
                        barcode=barcode,
                        isbn=item.isbn,
                        member_id=member_id,
                        borrowed_at=now,
                        due_date=now + timedelta(days=member.max_loan_days),
                    )
                    with self._registry_lock:
                        self._loans[loan.loan_id] = loan
                        self._active_loan_by_barcode[barcode] = loan
                    return loan

    def return_book(self, barcode: str) -> ReturnResult:
        item = self._get_item_or_raise(barcode)
        with self._registry_lock:
            active_loan = self._active_loan_by_barcode.get(barcode)
        if active_loan is None:
            raise LibraryError(f"No active loan found for barcode {barcode}")

        member = self._get_member_or_raise(active_loan.member_id)
        isbn_lock = self._get_isbn_lock(item.isbn)
        now = self._clock()
        events: list[NotificationEvent] = []

        with member.lock:
            with isbn_lock:
                with item.lock:
                    if active_loan.status != LoanStatus.ACTIVE:
                        raise LibraryError(f"Loan {active_loan.loan_id} is not ACTIVE")

                    overdue_days = max(0, (now.date() - active_loan.due_date.date()).days)
                    fine = self._fine_strategy.calculate_fine(overdue_days)

                    active_loan.returned_at = now
                    active_loan.fine_charged = fine
                    active_loan.status = LoanStatus.RETURNED

                    member.active_loan_barcodes.discard(barcode)
                    if fine > Decimal("0.00"):
                        member.unpaid_fines = (member.unpaid_fines + fine).quantize(
                            PENNY, rounding=ROUND_HALF_UP
                        )
                        if member.unpaid_fines > self._suspension_threshold:
                            member.status = MemberStatus.SUSPENDED
                            events.append(
                                NotificationEvent(
                                    member_id=member.member_id,
                                    event_type="MEMBER_SUSPENDED",
                                    message=f"Account suspended due to unpaid fines: ${member.unpaid_fines}",
                                    occurred_at=now,
                                )
                            )

                    with self._registry_lock:
                        self._active_loan_by_barcode.pop(barcode, None)

                    assigned_member = self._promote_next_waiter_locked(item, now, events)

        self._publisher.notify(events)
        return ReturnResult(
            loan_id=active_loan.loan_id,
            barcode=barcode,
            overdue_days=overdue_days,
            fine_charged=fine,
            assigned_to_member_id=assigned_member,
        )

    def join_waitlist(self, member_id: str, isbn: str) -> WaitlistReservation:
        member = self._get_member_or_raise(member_id)
        if self.catalog.search_by_isbn(isbn) is None:
            raise BookNotFoundError(f"Unknown ISBN: {isbn}")
        isbn_lock = self._get_isbn_lock(isbn)
        now = self._clock()

        with member.lock:
            with isbn_lock:
                with self._registry_lock:
                    barcodes = list(self._barcodes_by_isbn.get(isbn, []))
                for bc in barcodes:
                    item = self._items_by_barcode[bc]
                    with item.lock:
                        if item.status == BookItemStatus.AVAILABLE:
                            raise CopyAvailableError(
                                f"Copy {bc} of ISBN {isbn} is currently AVAILABLE"
                            )

                queue = self._waitlists[isbn]
                for existing in queue:
                    if existing.member_id == member_id and existing.status == ReservationStatus.WAITING:
                        raise DuplicateWaitlistError(
                            f"Member {member_id} is already on waitlist for {isbn}"
                        )
                for hold in self._active_holds_by_isbn[isbn]:
                    if hold.member_id == member_id and hold.status == ReservationStatus.READY_FOR_PICKUP:
                        raise DuplicateWaitlistError(
                            f"Member {member_id} already has a READY_FOR_PICKUP hold for {isbn}"
                        )

                res = WaitlistReservation(
                    reservation_id=f"wres_{uuid.uuid4().hex[:12]}",
                    isbn=isbn,
                    member_id=member_id,
                    created_at=now,
                )
                queue.append(res)
                return res

    def expire_holds(self) -> int:
        now = self._clock()
        events: list[NotificationEvent] = []
        expired_count = 0

        with self._registry_lock:
            isbns = list(self._active_holds_by_isbn.keys())

        for isbn in isbns:
            isbn_lock = self._get_isbn_lock(isbn)
            with isbn_lock:
                holds = self._active_holds_by_isbn[isbn]
                remaining_holds: list[WaitlistReservation] = []
                for hold in holds:
                    if (
                        hold.status == ReservationStatus.READY_FOR_PICKUP
                        and hold.hold_expires_at is not None
                        and now > hold.hold_expires_at
                    ):
                        hold.status = ReservationStatus.EXPIRED
                        expired_count += 1
                        events.append(
                            NotificationEvent(
                                member_id=hold.member_id,
                                event_type="HOLD_EXPIRED",
                                message=f"Pickup hold expired for ISBN {isbn}",
                                occurred_at=now,
                            )
                        )
                        if hold.assigned_barcode:
                            item = self._items_by_barcode[hold.assigned_barcode]
                            with item.lock:
                                self._promote_next_waiter_locked(item, now, events)
                    elif hold.status == ReservationStatus.READY_FOR_PICKUP:
                        remaining_holds.append(hold)
                self._active_holds_by_isbn[isbn] = remaining_holds

        self._publisher.notify(events)
        return expired_count

    def pay_fine(self, member_id: str, amount: Decimal) -> Decimal:
        if amount <= Decimal("0.00"):
            raise ValueError("Payment amount must be positive")
        member = self._get_member_or_raise(member_id)
        with member.lock:
            new_balance = max(Decimal("0.00"), member.unpaid_fines - amount).quantize(
                PENNY, rounding=ROUND_HALF_UP
            )
            member.unpaid_fines = new_balance
            if member.status == MemberStatus.SUSPENDED and new_balance <= self._suspension_threshold:
                member.status = MemberStatus.ACTIVE
            return new_balance

    def get_waitlist_length(self, isbn: str) -> int:
        with self._get_isbn_lock(isbn):
            return sum(
                1 for r in self._waitlists[isbn] if r.status == ReservationStatus.WAITING
            )

    def _promote_next_waiter_locked(
        self,
        item: BookItem,
        now: datetime,
        events: list[NotificationEvent],
    ) -> str | None:
        queue = self._waitlists[item.isbn]
        while queue:
            next_res = queue.popleft()
            if next_res.status != ReservationStatus.WAITING:
                continue
            item.status = BookItemStatus.RESERVED
            item.reserved_for_member_id = next_res.member_id
            next_res.status = ReservationStatus.READY_FOR_PICKUP
            next_res.assigned_barcode = item.barcode
            next_res.hold_expires_at = now + timedelta(hours=self._hold_hours)
            self._active_holds_by_isbn[item.isbn].append(next_res)
            events.append(
                NotificationEvent(
                    member_id=next_res.member_id,
                    event_type="WAITLIST_READY",
                    message=f"Copy {item.barcode} of ISBN {item.isbn} is ready for pickup",
                    occurred_at=now,
                )
            )
            return next_res.member_id

        item.status = BookItemStatus.AVAILABLE
        item.reserved_for_member_id = None
        return None

    def _get_member_or_raise(self, member_id: str) -> Member:
        with self._registry_lock:
            member = self._members.get(member_id)
        if member is None:
            raise MemberNotFoundError(f"Member not found: {member_id}")
        return member

    def _get_item_or_raise(self, barcode: str) -> BookItem:
        with self._registry_lock:
            item = self._items_by_barcode.get(barcode)
        if item is None:
            raise BookNotFoundError(f"BookItem not found: {barcode}")
        return item

    def _get_isbn_lock(self, isbn: str) -> threading.RLock:
        with self._registry_lock:
            return self._isbn_locks[isbn]
