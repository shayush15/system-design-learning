from enum import Enum

class VehicleType(Enum):
    BIKE = 1
    CAR = 2
    TRUCK = 3

class SlotType(Enum):
    BIKE = 1
    CAR = 2
    TRUCK = 3

class PaymentType(Enum):
    CASH = 1
    CARD = 2
    UPI = 3

class PaymentStatus(Enum):
    PENDING = 1
    SUCCESS = 2
    FAILED = 3

class TicketStatus(Enum):
    ACTIVE = 1
    PAID = 2
