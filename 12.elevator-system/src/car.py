from typing import List, Set

from enums import CarInMaintenanceError, CarStateType, Direction, InvalidFloorError
from models import CarSnapshot
from observers import FloorDisplayObserver


class ElevatorCar:
    """State-driven Elevator Car with separate up/down stop queues and observers."""

    def __init__(
        self,
        car_id: str,
        min_floor: int = 0,
        max_floor: int = 20,
        initial_floor: int = 0,
    ) -> None:
        self.car_id = car_id
        self.min_floor = min_floor
        self.max_floor = max_floor
        self.current_floor = initial_floor
        self.direction = Direction.IDLE
        self.state = CarStateType.IDLE
        self._up_stops: Set[int] = set()
        self._down_stops: Set[int] = set()
        self._observers: List[FloorDisplayObserver] = []

    def add_observer(self, observer: FloorDisplayObserver) -> None:
        self._observers.append(observer)

    def _notify(self) -> None:
        snap = self.snapshot()
        for obs in self._observers:
            obs.on_car_update(snap)

    def snapshot(self) -> CarSnapshot:
        return CarSnapshot(
            car_id=self.car_id,
            current_floor=self.current_floor,
            direction=self.direction,
            state=self.state,
            up_stops=frozenset(self._up_stops),
            down_stops=frozenset(self._down_stops),
        )

    def set_maintenance(self, enabled: bool) -> None:
        if enabled:
            self.state = CarStateType.MAINTENANCE
            self.direction = Direction.IDLE
            self._up_stops.clear()
            self._down_stops.clear()
        else:
            self.state = CarStateType.IDLE
            self.direction = Direction.IDLE
        self._notify()

    def add_stop(self, floor: int) -> None:
        if floor < self.min_floor or floor > self.max_floor:
            raise InvalidFloorError(
                f"Floor {floor} out of range [{self.min_floor}, {self.max_floor}]."
            )
        if self.state == CarStateType.MAINTENANCE:
            raise CarInMaintenanceError(f"{self.car_id} is in maintenance.")

        if floor == self.current_floor:
            self.state = CarStateType.DOOR_OPEN
            self._notify()
            return

        if floor > self.current_floor:
            self._up_stops.add(floor)
            if self.direction == Direction.IDLE:
                self.direction = Direction.UP
                self.state = CarStateType.MOVING_UP
        else:
            self._down_stops.add(floor)
            if self.direction == Direction.IDLE:
                self.direction = Direction.DOWN
                self.state = CarStateType.MOVING_DOWN

    def has_pending_stops(self) -> bool:
        return bool(self._up_stops or self._down_stops)

    def step(self) -> None:
        """Advance simulation by one discrete tick (move 1 floor or close/open door)."""
        if self.state == CarStateType.MAINTENANCE:
            return

        if self.state == CarStateType.DOOR_OPEN:
            self._update_direction_after_stop()
            return

        if self.direction == Direction.UP:
            if self._up_stops:
                self.current_floor += 1
                if self.current_floor in self._up_stops:
                    self._up_stops.remove(self.current_floor)
                    self.state = CarStateType.DOOR_OPEN
                else:
                    self.state = CarStateType.MOVING_UP
                self._notify()
            else:
                self._update_direction_after_stop()
        elif self.direction == Direction.DOWN:
            if self._down_stops:
                self.current_floor -= 1
                if self.current_floor in self._down_stops:
                    self._down_stops.remove(self.current_floor)
                    self.state = CarStateType.DOOR_OPEN
                else:
                    self.state = CarStateType.MOVING_DOWN
                self._notify()
            else:
                self._update_direction_after_stop()
        else:
            # IDLE: check if stops exist
            self._update_direction_after_stop()

    def _update_direction_after_stop(self) -> None:
        if self.direction == Direction.UP:
            if self._up_stops:
                self.state = CarStateType.MOVING_UP
            elif self._down_stops:
                self.direction = Direction.DOWN
                self.state = CarStateType.MOVING_DOWN
            else:
                self.direction = Direction.IDLE
                self.state = CarStateType.IDLE
        elif self.direction == Direction.DOWN:
            if self._down_stops:
                self.state = CarStateType.MOVING_DOWN
            elif self._up_stops:
                self.direction = Direction.UP
                self.state = CarStateType.MOVING_UP
            else:
                self.direction = Direction.IDLE
                self.state = CarStateType.IDLE
        else:
            if self._up_stops:
                self.direction = Direction.UP
                self.state = CarStateType.MOVING_UP
            elif self._down_stops:
                self.direction = Direction.DOWN
                self.state = CarStateType.MOVING_DOWN
            else:
                self.state = CarStateType.IDLE
        self._notify()
