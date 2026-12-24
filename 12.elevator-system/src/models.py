from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import FrozenSet

from enums import CarStateType, Direction, RequestSource


@dataclass(frozen=True)
class ElevatorRequest:
    floor: int
    direction: Direction
    source: RequestSource
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class CarSnapshot:
    car_id: str
    current_floor: int
    direction: Direction
    state: CarStateType
    up_stops: FrozenSet[int]
    down_stops: FrozenSet[int]
