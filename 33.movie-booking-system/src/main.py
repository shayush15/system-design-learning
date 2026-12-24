from decimal import Decimal
from models import ShowSeat
from service import BookingService


def run_demo() -> None:
    print("=== Movie Booking Simulation ===")
    svc = BookingService()
    svc.create_show("SHOW1", [ShowSeat("A1", Decimal("15.00")), ShowSeat("A2", Decimal("15.00"))])
    hold = svc.hold_seats("SHOW1", "u1", ["A1", "A2"])
    booking = svc.confirm_booking(hold.hold_id, "u1")
    print(f"Confirmed {booking.booking_id}: seats={booking.seat_ids} total=${booking.total_amount}")


if __name__ == "__main__":
    run_demo()
