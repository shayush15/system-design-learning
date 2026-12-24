import threading
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from enums import SeatStatus
from models import Booking, SeatHold, ShowSeat


class BookingService:
    def __init__(self, hold_minutes: int = 10):
        self._lock = threading.Lock()
        self._shows: dict[str, dict[str, ShowSeat]] = {}
        self._holds: dict[str, SeatHold] = {}
        self._bookings: dict[str, Booking] = {}
        self._hold_minutes = hold_minutes

    def create_show(self, show_id: str, seats: list[ShowSeat]) -> None:
        with self._lock:
            self._shows[show_id] = {s.seat_id: s for s in seats}

    def _evict_expired_for_show(self, show_seats: dict[str, ShowSeat], now: datetime) -> None:
        for seat in show_seats.values():
            if seat.status == SeatStatus.LOCKED and seat.lock_expires_at and now > seat.lock_expires_at:
                seat.status = SeatStatus.AVAILABLE
                seat.locked_by = None
                seat.lock_expires_at = None

    def hold_seats(
        self,
        show_id: str,
        user_id: str,
        seat_ids: list[str],
        now: datetime | None = None,
    ) -> SeatHold:
        if not seat_ids:
            raise ValueError("Must select at least one seat")
        ts = now or datetime.now(timezone.utc)
        with self._lock:
            show_seats = self._shows[show_id]
            self._evict_expired_for_show(show_seats, ts)
            for sid in seat_ids:
                seat = show_seats.get(sid)
                if not seat or seat.status != SeatStatus.AVAILABLE:
                    raise ValueError(f"Seat {sid} is not available")
            expires_at = ts + timedelta(minutes=self._hold_minutes)
            for sid in seat_ids:
                s = show_seats[sid]
                s.status = SeatStatus.LOCKED
                s.locked_by = user_id
                s.lock_expires_at = expires_at
            hold = SeatHold(show_id=show_id, user_id=user_id, seat_ids=list(seat_ids), expires_at=expires_at)
            self._holds[hold.hold_id] = hold
            return hold

    def confirm_booking(self, hold_id: str, user_id: str, now: datetime | None = None) -> Booking:
        ts = now or datetime.now(timezone.utc)
        with self._lock:
            hold = self._holds.get(hold_id)
            if not hold or hold.user_id != user_id:
                raise ValueError("Invalid hold")
            show_seats = self._shows[hold.show_id]
            self._evict_expired_for_show(show_seats, ts)
            if ts > hold.expires_at:
                self._holds.pop(hold_id, None)
                raise TimeoutError("Seat hold expired")
            total = Decimal("0.00")
            for sid in hold.seat_ids:
                seat = show_seats[sid]
                if seat.status != SeatStatus.LOCKED or seat.locked_by != user_id:
                    raise ValueError(f"Seat {sid} is no longer held by user")
                total += seat.price
            for sid in hold.seat_ids:
                seat = show_seats[sid]
                seat.status = SeatStatus.BOOKED
                seat.lock_expires_at = None
            self._holds.pop(hold_id, None)
            booking = Booking(hold.show_id, user_id, list(hold.seat_ids), total.quantize(Decimal("0.01")))
            self._bookings[booking.booking_id] = booking
            return booking
