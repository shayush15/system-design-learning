from abc import ABC, abstractmethod
from typing import List

from enums import CarStateType, Direction, NoAvailableCarError
from models import CarSnapshot, ElevatorRequest


class SchedulingStrategy(ABC):
    """Strategy interface for selecting the best elevator car for an external request."""

    @abstractmethod
    def select_car(
        self, cars: List[CarSnapshot], request: ElevatorRequest
    ) -> CarSnapshot:
        pass


def _operational_cars(cars: List[CarSnapshot]) -> List[CarSnapshot]:
    eligible = [c for c in cars if c.state != CarStateType.MAINTENANCE]
    if not eligible:
        raise NoAvailableCarError("All elevator cars are currently in maintenance.")
    return eligible


class NearestCarStrategy(SchedulingStrategy):
    """Selects the operational car with minimum Manhattan floor distance."""

    def select_car(
        self, cars: List[CarSnapshot], request: ElevatorRequest
    ) -> CarSnapshot:
        eligible = _operational_cars(cars)
        return min(eligible, key=lambda c: abs(c.current_floor - request.floor))


class LookStrategy(SchedulingStrategy):
    """LOOK algorithm: prefers cars already moving toward the request in the same direction."""

    def select_car(
        self, cars: List[CarSnapshot], request: ElevatorRequest
    ) -> CarSnapshot:
        eligible = _operational_cars(cars)
        return min(eligible, key=lambda c: self._cost(c, request))

    def _cost(self, car: CarSnapshot, req: ElevatorRequest) -> int:
        dist = abs(car.current_floor - req.floor)
        load_penalty = len(car.up_stops) + len(car.down_stops)

        if car.direction == Direction.IDLE:
            return dist + load_penalty

        # Car moving UP and request is ahead & UP
        if (
            car.direction == Direction.UP
            and req.direction == Direction.UP
            and req.floor >= car.current_floor
        ):
            return dist + load_penalty

        # Car moving DOWN and request is ahead & DOWN
        if (
            car.direction == Direction.DOWN
            and req.direction == Direction.DOWN
            and req.floor <= car.current_floor
        ):
            return dist + load_penalty

        # Otherwise car must finish its current sweep before reversing
        if car.direction == Direction.UP and car.up_stops:
            furthest = max(car.up_stops)
            return abs(furthest - car.current_floor) + abs(furthest - req.floor) + load_penalty
        if car.direction == Direction.DOWN and car.down_stops:
            furthest = min(car.down_stops)
            return abs(car.current_floor - furthest) + abs(req.floor - furthest) + load_penalty

        return dist + 20 + load_penalty


class ScanStrategy(SchedulingStrategy):
    """SCAN (elevator) algorithm: sweeps to building extremes before reversing."""

    def __init__(self, min_floor: int, max_floor: int) -> None:
        self.min_floor = min_floor
        self.max_floor = max_floor

    def select_car(
        self, cars: List[CarSnapshot], request: ElevatorRequest
    ) -> CarSnapshot:
        eligible = _operational_cars(cars)
        return min(eligible, key=lambda c: self._cost(c, request))

    def _cost(self, car: CarSnapshot, req: ElevatorRequest) -> int:
        if car.direction == Direction.IDLE:
            return abs(car.current_floor - req.floor)
        if car.direction == Direction.UP:
            if req.direction == Direction.UP and req.floor >= car.current_floor:
                return req.floor - car.current_floor
            return (self.max_floor - car.current_floor) + (self.max_floor - req.floor)
        # Moving DOWN
        if req.direction == Direction.DOWN and req.floor <= car.current_floor:
            return car.current_floor - req.floor
        return (car.current_floor - self.min_floor) + (req.floor - self.min_floor)
