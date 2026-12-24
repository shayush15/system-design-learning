import threading
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional
from enums import PaymentType, TicketStatus, VEHICLE_SPOT_COMPATIBILITY
from models_spot import ParkingSpot
from models_ticket_payment import (
    MockPaymentProcessor,
    ParkingTicket,
    Payment,
    PaymentProcessor,
)
from models_vehicle import Vehicle
from observers import AvailabilityPublisher, ParkingFloor
from pricing import PricingStrategy


class SpotAllocationStrategy(ABC):
    """Strategy Pattern: decouples how floors/spots are chosen from ParkingLot."""

    @abstractmethod
    def allocate(self, floors: list[ParkingFloor], vehicle: Vehicle) -> Optional[ParkingSpot]:
        pass


class NearestCompatibleSpotStrategy(SpotAllocationStrategy):
    """Prefers the smallest compatible spot type across lowest/nearest floors first."""

    def allocate(self, floors: list[ParkingFloor], vehicle: Vehicle) -> Optional[ParkingSpot]:
        preferred_types = VEHICLE_SPOT_COMPATIBILITY.get(vehicle.vehicle_type, ())
        ordered_floors = sorted(floors, key=lambda f: f.floor_number)
        for spot_type in preferred_types:
            for floor in ordered_floors:
                spot = floor.find_and_assign_spot(vehicle, spot_type)
                if spot is not None:
                    return spot
        return None


class ParkingLot:
    """Thread-safe Parking Lot facade.

    Note on Singleton vs DI: In production Python (and testable LLD code), we avoid
    enforcing a global mutable Singleton. Create one ParkingLot per lot in your
    composition root / FastAPI app state and inject dependencies explicitly.
    """

    def __init__(
        self,
        name: str = "Main Lot",
        publisher: Optional[AvailabilityPublisher] = None,
        allocation_strategy: Optional[SpotAllocationStrategy] = None,
        payment_processor: Optional[PaymentProcessor] = None,
    ):
        self.name = name
        self.publisher = publisher or AvailabilityPublisher()
        self._allocation_strategy = allocation_strategy or NearestCompatibleSpotStrategy()
        self._payment_processor = payment_processor or MockPaymentProcessor()
        self._lock = threading.Lock()
        self._floors: dict[int, ParkingFloor] = {}
        self._active_tickets: dict[str, ParkingTicket] = {}
        self._active_plate_index: dict[str, str] = {}

    def add_floor(self, floor: ParkingFloor) -> None:
        with self._lock:
            self._floors[floor.floor_number] = floor

    def assign_spot(
        self,
        vehicle: Vehicle,
        entry_time: Optional[datetime] = None,
    ) -> Optional[ParkingTicket]:
        with self._lock:
            if vehicle.license_plate in self._active_plate_index:
                raise ValueError(f"Vehicle {vehicle.license_plate} is already parked")
            floors_snapshot = list(self._floors.values())

        spot = self._allocation_strategy.allocate(floors_snapshot, vehicle)
        if spot is None:
            return None

        ticket = ParkingTicket(vehicle, spot, entry_time=entry_time)
        with self._lock:
            # Re-check in case same plate raced at two entry gates simultaneously.
            if vehicle.license_plate in self._active_plate_index:
                floor = self._floors.get(spot.floor_number)
                if floor:
                    floor.release_spot(spot)
                raise ValueError(f"Vehicle {vehicle.license_plate} is already parked")
            self._active_tickets[ticket.ticket_id] = ticket
            self._active_plate_index[vehicle.license_plate] = ticket.ticket_id
        return ticket

    def find_active_ticket_by_plate(self, license_plate: str) -> Optional[ParkingTicket]:
        normalized = license_plate.strip().upper()
        with self._lock:
            ticket_id = self._active_plate_index.get(normalized)
            return self._active_tickets.get(ticket_id) if ticket_id else None

    def checkout(
        self,
        ticket_id: str,
        payment_type: PaymentType,
        pricing_strategy: PricingStrategy,
        idempotency_key: Optional[str] = None,
        exit_time: Optional[datetime] = None,
        mark_lost: bool = False,
    ) -> Decimal:
        with self._lock:
            ticket = self._active_tickets.get(ticket_id)
        if not ticket:
            raise ValueError(f"Active ticket not found: {ticket_id}")

        # Atomic ticket state guard prevents concurrent double-charging on same ticket.
        with ticket.lock:
            if ticket.status in (TicketStatus.PAID, TicketStatus.LOST):
                raise ValueError(f"Ticket {ticket_id} is already settled ({ticket.status.value})")
            if ticket.status == TicketStatus.PAYING:
                raise RuntimeError(f"Checkout already in progress for ticket {ticket_id}")
            ticket.status = TicketStatus.PAYING
            ticket.exit_time = exit_time or datetime.now(timezone.utc)
            amount = pricing_strategy.calculate_fee(ticket)

        payment = Payment(amount, payment_type, idempotency_key=idempotency_key or f"checkout:{ticket_id}")
        paid = payment.process(self._payment_processor)

        with ticket.lock:
            ticket.payment = payment
            if not paid:
                # Roll back ticket to ACTIVE so driver can retry with another method.
                ticket.status = TicketStatus.ACTIVE
                ticket.exit_time = None
                raise RuntimeError("Payment failed; spot remains occupied and ticket stays ACTIVE")
            ticket.status = TicketStatus.LOST if mark_lost else TicketStatus.PAID

        with self._lock:
            self._active_tickets.pop(ticket_id, None)
            self._active_plate_index.pop(ticket.vehicle.license_plate, None)
            floor = self._floors.get(ticket.floor_number)

        if floor:
            floor.release_spot(ticket.spot)

        return payment.amount

    def get_availability_snapshot(self) -> dict[tuple[int, str], int]:
        return self.publisher.snapshot()
