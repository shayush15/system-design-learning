import threading
from typing import Dict, List

from car import ElevatorCar
from enums import Direction, RequestSource
from models import CarSnapshot, ElevatorRequest
from strategies import LookStrategy, SchedulingStrategy


class ElevatorDispatcher:
    """Thread-safe multi-elevator dispatcher coordinating car selection and ticks."""

    def __init__(
        self,
        cars: List[ElevatorCar],
        strategy: SchedulingStrategy | None = None,
    ) -> None:
        if not cars:
            raise ValueError("Dispatcher requires at least one elevator car.")
        self._cars: Dict[str, ElevatorCar] = {c.car_id: c for c in cars}
        self._strategy: SchedulingStrategy = strategy or LookStrategy()
        self._lock = threading.RLock()

    def set_strategy(self, strategy: SchedulingStrategy) -> None:
        with self._lock:
            self._strategy = strategy

    def request_external(self, floor: int, direction: Direction) -> str:
        with self._lock:
            req = ElevatorRequest(
                floor=floor,
                direction=direction,
                source=RequestSource.EXTERNAL,
            )
            snapshots = [c.snapshot() for c in self._cars.values()]
            chosen = self._strategy.select_car(snapshots, req)
            self._cars[chosen.car_id].add_stop(floor)
            return chosen.car_id

    def request_internal(self, car_id: str, target_floor: int) -> None:
        with self._lock:
            car = self._cars.get(car_id)
            if car is None:
                raise KeyError(f"Unknown car_id: {car_id}")
            car.add_stop(target_floor)

    def set_maintenance(self, car_id: str, enabled: bool) -> None:
        with self._lock:
            car = self._cars.get(car_id)
            if car is None:
                raise KeyError(f"Unknown car_id: {car_id}")
            car.set_maintenance(enabled)

    def step_all(self) -> None:
        with self._lock:
            for car in self._cars.values():
                car.step()

    def run_until_idle(self, max_ticks: int = 200) -> int:
        with self._lock:
            ticks = 0
            while ticks < max_ticks and any(
                c.has_pending_stops() for c in self._cars.values()
            ):
                self.step_all()
                ticks += 1
            # One extra tick if any car is still DOOR_OPEN
            if any(c.state.name == "DOOR_OPEN" for c in self._cars.values()):
                self.step_all()
                ticks += 1
            return ticks

    def snapshots(self) -> List[CarSnapshot]:
        with self._lock:
            return [c.snapshot() for c in self._cars.values()]
