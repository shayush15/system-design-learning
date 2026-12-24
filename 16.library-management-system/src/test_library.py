from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from enums import BookItemStatus, MemberStatus, MemberTier, ReservationStatus
from models import (
    Book,
    BookItemUnavailableError,
    BorrowLimitExceededError,
    CopyAvailableError,
    DuplicateWaitlistError,
    Member,
    MemberSuspendedError,
)
from observers import LibraryEventPublisher, MemberNotificationObserver
from service import LibraryService
from strategies import (
    CappedFineDecorator,
    FlatDailyFineStrategy,
    TieredProgressiveFineStrategy,
)


class FakeClock:
    def __init__(self, start: datetime) -> None:
        self.now = start

    def __call__(self) -> datetime:
        return self.now

    def advance(self, *, days: int = 0, hours: int = 0) -> None:
        self.now += timedelta(days=days, hours=hours)


class TestLibraryManagementSystem(unittest.TestCase):
    def setUp(self) -> None:
        self.clock = FakeClock(datetime(2026, 2, 1, 10, 0, 0, tzinfo=timezone.utc))
        self.publisher = LibraryEventPublisher()
        self.notifier = MemberNotificationObserver()
        self.publisher.subscribe(self.notifier)

        self.svc = LibraryService(
            fine_strategy=FlatDailyFineStrategy(Decimal("0.50")),
            publisher=self.publisher,
            clock=self.clock,
            hold_hours=48,
            suspension_fine_threshold=Decimal("10.00"),
        )
        self.book1 = Book("9780134190440", "The Go Programming Language", ("Alan Donovan", "Brian Kernighan"), "Programming", 2015)
        self.book2 = Book("9781449373320", "Designing Data-Intensive Applications", ("Martin Kleppmann",), "Distributed Systems", 2017)
        self.svc.add_book_copy(self.book1, "BC-GO-1", "A1")
        self.svc.add_book_copy(self.book2, "BC-DDIA-1", "A2")
        self.svc.register_member(Member("m1", "Alice", MemberTier.STANDARD))
        self.svc.register_member(Member("m2", "Bob", MemberTier.PREMIUM))
        self.svc.register_member(Member("m3", "Charlie", MemberTier.STANDARD))

    def test_catalog_search_by_title_author_isbn(self) -> None:
        self.assertEqual(self.svc.catalog.search_by_isbn("9780134190440"), self.book1)
        self.assertEqual(self.svc.catalog.search_by_title("data-intensive"), [self.book2])
        self.assertEqual(self.svc.catalog.search_by_author("kernighan"), [self.book1])

    def test_borrowing_limit_enforced(self) -> None:
        for i in range(3):
            b = Book(f"ISBN-{i}", f"Book {i}", ("Author",), "Tech", 2020)
            self.svc.add_book_copy(b, f"BC-{i}", "R1")
            self.svc.checkout_book("m1", f"BC-{i}")

        with self.assertRaises(BorrowLimitExceededError):
            self.svc.checkout_book("m1", "BC-GO-1")

    def test_waitlist_fifo_promotion_and_pickup(self) -> None:
        self.svc.checkout_book("m1", "BC-GO-1")
        r_bob = self.svc.join_waitlist("m2", self.book1.isbn)
        r_charlie = self.svc.join_waitlist("m3", self.book1.isbn)

        # Duplicate waitlist rejected
        with self.assertRaises(DuplicateWaitlistError):
            self.svc.join_waitlist("m2", self.book1.isbn)

        # Return assigns copy to Bob (head of FIFO queue)
        ret = self.svc.return_book("BC-GO-1")
        self.assertEqual(ret.assigned_to_member_id, "m2")
        self.assertEqual(r_bob.status, ReservationStatus.READY_FOR_PICKUP)
        self.assertEqual(r_charlie.status, ReservationStatus.WAITING)

        # Charlie cannot steal Bob's reserved copy
        with self.assertRaises(BookItemUnavailableError):
            self.svc.checkout_book("m3", "BC-GO-1")

        # Bob checks out his reserved copy
        loan = self.svc.checkout_book("m2", "BC-GO-1")
        self.assertEqual(loan.member_id, "m2")
        self.assertEqual(r_bob.status, ReservationStatus.FULFILLED)

    def test_join_waitlist_rejected_when_copy_available(self) -> None:
        with self.assertRaises(CopyAvailableError):
            self.svc.join_waitlist("m1", self.book1.isbn)

    def test_hold_expiration_cascades_to_next_waiter(self) -> None:
        self.svc.checkout_book("m1", "BC-GO-1")
        r_bob = self.svc.join_waitlist("m2", self.book1.isbn)
        r_charlie = self.svc.join_waitlist("m3", self.book1.isbn)

        self.svc.return_book("BC-GO-1")
        self.clock.advance(hours=49)
        expired = self.svc.expire_holds()
        self.assertEqual(expired, 1)
        self.assertEqual(r_bob.status, ReservationStatus.EXPIRED)
        self.assertEqual(r_charlie.status, ReservationStatus.READY_FOR_PICKUP)

    def test_decimal_fine_strategies_and_suspension_reactivation(self) -> None:
        tiered = CappedFineDecorator(
            TieredProgressiveFineStrategy(Decimal("0.50"), Decimal("1.25"), tier_cutoff_days=7),
            max_cap=Decimal("15.00"),
        )
        # 10 days = 7 * 0.50 + 3 * 1.25 = 3.50 + 3.75 = 7.25
        self.assertEqual(tiered.calculate_fine(10), Decimal("7.25"))
        # 30 days capped at 15.00
        self.assertEqual(tiered.calculate_fine(30), Decimal("15.00"))

        # Test suspension on > $10.00 unpaid fines
        self.svc.checkout_book("m1", "BC-GO-1")
        self.clock.advance(days=35)  # 21 days overdue * 0.50 = 10.50
        ret = self.svc.return_book("BC-GO-1")
        self.assertEqual(ret.fine_charged, Decimal("10.50"))
        self.assertEqual(self.svc._members["m1"].status, MemberStatus.SUSPENDED)

        with self.assertRaises(MemberSuspendedError):
            self.svc.checkout_book("m1", "BC-DDIA-1")

        # Pay fine down to $0.50 -> reactivated
        bal = self.svc.pay_fine("m1", Decimal("10.00"))
        self.assertEqual(bal, Decimal("0.50"))
        self.assertEqual(self.svc._members["m1"].status, MemberStatus.ACTIVE)

    def test_concurrent_last_copy_checkout_only_one_succeeds(self) -> None:
        for i in range(12):
            self.svc.register_member(Member(f"u-{i}", f"User {i}"))

        def attempt(i: int) -> bool:
            try:
                self.svc.checkout_book(f"u-{i}", "BC-GO-1")
                return True
            except BookItemUnavailableError:
                return False

        with ThreadPoolExecutor(max_workers=12) as pool:
            wins = sum(1 for ok in pool.map(attempt, range(12)) if ok)

        self.assertEqual(wins, 1)
        self.assertEqual(self.svc._items_by_barcode["BC-GO-1"].status, BookItemStatus.LOANED)


if __name__ == "__main__":
    unittest.main()
