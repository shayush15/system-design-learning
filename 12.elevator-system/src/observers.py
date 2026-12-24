from abc import ABC, abstractmethod
from typing import List

from models import CarSnapshot


class FloorDisplayObserver(ABC):
    """Observer notified whenever an elevator car changes floor, direction, or door state."""

    @abstractmethod
    def on_car_update(self, snapshot: CarSnapshot) -> None:
        pass


class ConsoleDisplayObserver(FloorDisplayObserver):
    def on_car_update(self, snapshot: CarSnapshot) -> None:
        print(
            f"  [Display] {snapshot.car_id} | Floor {snapshot.current_floor:2d} | "
            f"{snapshot.state.value:<11} | Dir: {snapshot.direction.value}"
        )


class RecordingDisplayObserver(FloorDisplayObserver):
    """In-memory observer useful for assertions and telemetry verification."""

    def __init__(self) -> None:
        self.events: List[CarSnapshot] = []

    def on_car_update(self, snapshot: CarSnapshot) -> None:
        self.events.append(snapshot)
