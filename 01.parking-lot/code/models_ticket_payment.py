import uuid
from datetime import datetime
from enums import TicketStatus, PaymentStatus, PaymentType
from models_vehicle import Vehicle
from models_slot import ParkingSlot

class Payment:
    def __init__(self, amount: int, method: PaymentType):
        self.amount = amount
        self.method = method
        self.payment_id = str(uuid.uuid4())
        self.timestamp = datetime.now()
        self.status = PaymentStatus.PENDING

    def process_payment(self):
        self.status = PaymentStatus.SUCCESS
        print(f"Payment processed of amount {self.amount} using {self.method.name}")
        return True

class ParkingTicket:
    def __init__(self, vehicle: Vehicle, slot: ParkingSlot, floor_number: int):
        self.ticket_id = str(uuid.uuid4())
        self.slot = slot
        self.floor_number = floor_number
        self.vehicle = vehicle
        self.entry_time = datetime.now()
        self.exit_time = None
        self.status = TicketStatus.ACTIVE
        self.payment = None
