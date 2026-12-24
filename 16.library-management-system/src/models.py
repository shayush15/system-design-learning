from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
import threading

from enums import (
    BookItemStatus,
    LoanStatus,
    MemberStatus,
    MemberTier,
    ReservationStatus,
)


class LibraryError(Exception):
    """Base domain exception for the library system."""


class BookNotFoundError(LibraryError):
    """Raised when an ISBN or barcode does not exist."""


class MemberNotFoundError(LibraryError):
    """Raised when a member_id does not exist."""


class MemberSuspendedError(LibraryError):
    """Raised when a suspended member attempts to borrow."""


class BorrowLimitExceededError(LibraryError):
    """Raised when a member reaches their tier borrowing limit."""


class BookItemUnavailableError(LibraryError):
    """Raised when a physical copy cannot be checked out."""


class CopyAvailableError(LibraryError):
    """Raised when joining a waitlist while an available copy exists."""


class DuplicateWaitlistError(LibraryError):
    """Raised when a member is already waiting for the same ISBN."""


TIER_LIMITS: dict[MemberTier, tuple[int, int]] = {
    MemberTier.STANDARD: (3, 14),  # (max_books, max_loan_days)
    MemberTier.PREMIUM: (5, 30),
}


@dataclass(frozen=True)
class Book:
    isbn: str
    title: str
    authors: tuple[str, ...]
    subject: str
    publication_year: int


@dataclass
class BookItem:
    barcode: str
    isbn: str
    rack_location: str
    status: BookItemStatus = BookItemStatus.AVAILABLE
    reserved_for_member_id: str | None = None
    lock: threading.RLock = field(default_factory=threading.RLock, repr=False, compare=False)


@dataclass
class Member:
    member_id: str
    name: str
    tier: MemberTier = MemberTier.STANDARD
    status: MemberStatus = MemberStatus.ACTIVE
    unpaid_fines: Decimal = Decimal("0.00")
    active_loan_barcodes: set[str] = field(default_factory=set)
    lock: threading.RLock = field(default_factory=threading.RLock, repr=False, compare=False)

    @property
    def max_books_limit(self) -> int:
        return TIER_LIMITS[self.tier][0]

    @property
    def max_loan_days(self) -> int:
        return TIER_LIMITS[self.tier][1]


@dataclass
class Loan:
    loan_id: str
    barcode: str
    isbn: str
    member_id: str
    borrowed_at: datetime
    due_date: datetime
    returned_at: datetime | None = None
    fine_charged: Decimal = Decimal("0.00")
    status: LoanStatus = LoanStatus.ACTIVE


@dataclass
class WaitlistReservation:
    reservation_id: str
    isbn: str
    member_id: str
    created_at: datetime
    status: ReservationStatus = ReservationStatus.WAITING
    assigned_barcode: str | None = None
    hold_expires_at: datetime | None = None


@dataclass(frozen=True)
class ReturnResult:
    loan_id: str
    barcode: str
    overdue_days: int
    fine_charged: Decimal
    assigned_to_member_id: str | None


@dataclass(frozen=True)
class NotificationEvent:
    member_id: str
    event_type: str
    message: str
    occurred_at: datetime
