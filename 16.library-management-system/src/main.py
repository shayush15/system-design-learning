from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from enums import MemberTier
from models import Book, BookItemUnavailableError, Member
from observers import LibraryEventPublisher, MemberNotificationObserver
from service import LibraryService
from strategies import CappedFineDecorator, TieredProgressiveFineStrategy


class FakeClock:
    def __init__(self, start: datetime) -> None:
        self.now = start

    def __call__(self) -> datetime:
        return self.now

    def advance_days(self, days: int) -> None:
        self.now += timedelta(days=days)


def run_demo() -> None:
    clock = FakeClock(datetime(2026, 2, 1, 10, 0, 0, tzinfo=timezone.utc))
    publisher = LibraryEventPublisher()
    notifier = MemberNotificationObserver()
    publisher.subscribe(notifier)

    fine_strategy = CappedFineDecorator(
        TieredProgressiveFineStrategy(Decimal("0.50"), Decimal("1.25"), tier_cutoff_days=7),
        max_cap=Decimal("20.00"),
    )
    svc = LibraryService(fine_strategy=fine_strategy, publisher=publisher, clock=clock)

    ddia = Book("9781449373320", "Designing Data-Intensive Applications", ("Martin Kleppmann",), "Distributed Systems", 2017)
    svc.add_book_copy(ddia, "BC-DDIA-1", "A3-12")
    svc.register_member(Member("mem-1", "Alice", MemberTier.STANDARD))
    svc.register_member(Member("mem-2", "Bob", MemberTier.PREMIUM))

    print("1. Catalog Search:")
    print(f"   Search 'Kleppmann': {[b.title for b in svc.catalog.search_by_author('Kleppmann')]}")

    print("2. Checkout & Waitlist:")
    loan = svc.checkout_book("mem-1", "BC-DDIA-1")
    print(f"   Alice checked out {loan.barcode}, due {loan.due_date.date()}")
    svc.join_waitlist("mem-2", ddia.isbn)
    print(f"   Bob joined waitlist; queue length={svc.get_waitlist_length(ddia.isbn)}")

    print("3. Overdue Return + FIFO Promotion:")
    clock.advance_days(20)  # 6 days overdue for STANDARD (14-day limit)
    res = svc.return_book("BC-DDIA-1")
    print(f"   Returned: overdue_days={res.overdue_days}, fine=${res.fine_charged}, assigned_to={res.assigned_to_member_id}")
    print(f"   Notifications: {[(n.member_id, n.event_type) for n in notifier.notifications]}")

    print("4. Concurrent Last-Copy Race (10 members racing for 1 copy):")
    rare = Book("9780132350884", "Clean Code", ("Robert C. Martin",), "Software Engineering", 2008)
    svc.add_book_copy(rare, "BC-CC-1", "B1-01")
    for i in range(10):
        svc.register_member(Member(f"racer-{i}", f"Racer {i}"))

    def race(i: int) -> bool:
        try:
            svc.checkout_book(f"racer-{i}", "BC-CC-1")
            return True
        except BookItemUnavailableError:
            return False

    with ThreadPoolExecutor(max_workers=10) as pool:
        wins = sum(1 for ok in pool.map(race, range(10)) if ok)
    print(f"   Winners: {wins} (expected 1)")


if __name__ == "__main__":
    run_demo()
