from enum import Enum


class TableStatus(Enum):
    AVAILABLE = "AVAILABLE"
    OCCUPIED = "OCCUPIED"


class OrderStatus(Enum):
    PLACED = "PLACED"
    PREPARING = "PREPARING"
    READY = "READY"
    SERVED = "SERVED"
    PAID = "PAID"
    CANCELLED = "CANCELLED"


class MenuCategory(Enum):
    STARTER = "STARTER"
    MAIN = "MAIN"
    DESSERT = "DESSERT"
    BEVERAGE = "BEVERAGE"


class ReservationStatus(Enum):
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
