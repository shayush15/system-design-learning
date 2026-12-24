import math
import uuid
from dataclasses import dataclass, field
from decimal import Decimal
from enums import DeliveryOrderStatus


@dataclass(frozen=True)
class Location:
    lat: float
    lng: float

    def distance_to(self, other: "Location") -> float:
        return math.hypot(self.lat - other.lat, self.lng - other.lng)


@dataclass(frozen=True)
class Restaurant:
    restaurant_id: str
    name: str
    location: Location
    menu: dict[str, Decimal]


@dataclass
class Courier:
    courier_id: str
    name: str
    location: Location
    available: bool = True


@dataclass
class DeliveryOrder:
    customer_id: str
    restaurant_id: str
    items: list[tuple[str, int]]
    total: Decimal
    order_id: str = field(default_factory=lambda: f"dord_{uuid.uuid4().hex[:8]}")
    status: DeliveryOrderStatus = DeliveryOrderStatus.PLACED
    courier_id: str | None = None
