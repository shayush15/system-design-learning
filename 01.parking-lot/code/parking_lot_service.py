import threading
from datetime import datetime
from enums import TicketStatus, PaymentType
from models_vehicle import Vehicle
from models_slot import ParkingSlot
from models_ticket_payment import Payment, ParkingTicket
from pricing import PricingStrategy
from observers import SlotPublisher, ParkingFloor

class ParkingLot:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self.floors = {}
            self.active_tickets = {}
            self.slot_publisher = SlotPublisher()
            self._initialized = True

    def add_floors(self, floor: ParkingFloor):
        self.floors[floor.floor_number] = floor

    def assign_slot(self, vehicle: Vehicle, slot_type):
        for floor in self.floors.values():
            slot = floor.find_empty_slot(vehicle, slot_type)
            if slot:
                ticket = ParkingTicket(vehicle, slot, floor.floor_number)
                self.active_tickets[ticket.ticket_id] = ticket
                return ticket
        return None

    def checkout(self, ticket_id: str, payment_type: PaymentType, pricing_strategy: PricingStrategy):
        current_time = datetime.now()
        ticket = self.active_tickets.get(ticket_id)
        if not ticket or ticket.status == TicketStatus.PAID:
            raise ValueError("Invalid or already paid ticket")
        
        amount = pricing_strategy.calculate_fee(ticket)
        payment = Payment(amount, payment_type)
        if payment.process_payment():
            ticket.exit_time = current_time
            ticket.status = TicketStatus.PAID
            ticket.payment = payment
            
            floor = self.floors.get(ticket.floor_number)
            if floor:
                floor.release_slot(ticket.slot)

            del self.active_tickets[ticket_id]
            return amount
        else:
            raise RuntimeError("Payment failed")
