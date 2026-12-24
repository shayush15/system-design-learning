from enum import Enum


class VehicleType(Enum):
    MOTORCYCLE = "MOTORCYCLE"
    CAR = "CAR"
    ELECTRIC_CAR = "ELECTRIC_CAR"
    VAN = "VAN"
    TRUCK = "TRUCK"


class SpotType(Enum):
    MOTORCYCLE = "MOTORCYCLE"
    COMPACT = "COMPACT"
    LARGE = "LARGE"
    ELECTRIC = "ELECTRIC"


# Fallback order: smallest compatible spot first to maximize utilization.
VEHICLE_SPOT_COMPATIBILITY: dict[VehicleType, tuple[SpotType, ...]] = {
    VehicleType.MOTORCYCLE: (SpotType.MOTORCYCLE, SpotType.COMPACT, SpotType.LARGE),
    VehicleType.CAR: (SpotType.COMPACT, SpotType.LARGE),
    VehicleType.ELECTRIC_CAR: (SpotType.ELECTRIC, SpotType.COMPACT, SpotType.LARGE),
    VehicleType.VAN: (SpotType.LARGE,),
    VehicleType.TRUCK: (SpotType.LARGE,),
}


class PaymentType(Enum):
    CASH = "CASH"
    CARD = "CARD"
    UPI = "UPI"
    WALLET = "WALLET"


class PaymentStatus(Enum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class TicketStatus(Enum):
    ACTIVE = "ACTIVE"
    PAYING = "PAYING"
    PAID = "PAID"
    LOST = "LOST"
