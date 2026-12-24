import math
import uuid
from dataclasses import dataclass, field
from decimal import Decimal
from enums import TripStatus


@dataclass(frozen=True)
class GeoPoint:
    lat: float
    lng: float

    def distance_km(self, other: "GeoPoint") -> float:
        return math.hypot(self.lat - other.lat, self.lng - other.lng) * 111.0


@dataclass
class Driver:
    driver_id: str
    name: str
    location: GeoPoint
    available: bool = True


@dataclass
class Trip:
    rider_id: str
    driver_id: str
    pickup: GeoPoint
    dropoff: GeoPoint
    fare: Decimal
    trip_id: str = field(default_factory=lambda: f"trp_{uuid.uuid4().hex[:8]}")
    status: TripStatus = TripStatus.MATCHED
