from enum import Enum


class VehicleType(Enum):
    SEDAN = "SEDAN"
    SUV = "SUV"
    EV = "EV"


class ReservationStatus(Enum):
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"
