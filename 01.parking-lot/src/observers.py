import threading
from abc import ABC, abstractmethod
from typing import Optional
from enums import SpotType
from models_spot import ParkingSpot
from models_vehicle import Vehicle


class SpotObserver(ABC):
    @abstractmethod
    def update(self, floor_number: int, spot_type: SpotType, free_count: int) -> None:
        pass


class AvailabilityPublisher:
    """Thread-safe O(1) availability counter & observer broadcaster.

    Important concurrency rule: always snapshot observers under the lock and
    invoke callbacks *outside* the lock to prevent deadlocks or slow listeners
    stalling gate transactions.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._observers: list[SpotObserver] = []
        self._availability_map: dict[tuple[int, SpotType], int] = {}

    def add_observer(self, observer: SpotObserver) -> None:
        with self._lock:
            self._observers.append(observer)

    def remove_observer(self, observer: SpotObserver) -> None:
        with self._lock:
            self._observers = [o for o in self._observers if o is not observer]

    def register_spot(self, floor_number: int, spot_type: SpotType, is_free: bool) -> None:
        """O(1) incremental registration (avoids O(N^2) recount on floor setup)."""
        if not is_free:
            return
        with self._lock:
            key = (floor_number, spot_type)
            self._availability_map[key] = self._availability_map.get(key, 0) + 1

    def update_availability(self, floor_number: int, spot_type: SpotType, delta: int) -> int:
        with self._lock:
            key = (floor_number, spot_type)
            new_count = max(0, self._availability_map.get(key, 0) + delta)
            self._availability_map[key] = new_count
            observers_snapshot = list(self._observers)

        for observer in observers_snapshot:
            observer.update(floor_number, spot_type, new_count)
        return new_count

    def get_free_count(self, floor_number: int, spot_type: SpotType) -> int:
        with self._lock:
            return self._availability_map.get((floor_number, spot_type), 0)

    def snapshot(self) -> dict[tuple[int, str], int]:
        with self._lock:
            return {(f, st.value): count for (f, st), count in self._availability_map.items()}


class DisplayBoard(SpotObserver):
    def __init__(self, board_id: str, verbose: bool = True):
        self.board_id = board_id
        self.verbose = verbose
        self._lock = threading.Lock()
        self.last_seen: dict[tuple[int, SpotType], int] = {}

    def update(self, floor_number: int, spot_type: SpotType, free_count: int) -> None:
        with self._lock:
            self.last_seen[(floor_number, spot_type)] = free_count
        if self.verbose:
            print(f"[DisplayBoard {self.board_id}] Floor {floor_number} | {spot_type.value}: {free_count} free")


class ParkingFloor:
    def __init__(self, floor_number: int, publisher: AvailabilityPublisher):
        self.floor_number = floor_number
        self._publisher = publisher
        self._lock = threading.Lock()
        self._spots_by_type: dict[SpotType, list[ParkingSpot]] = {st: [] for st in SpotType}

    def add_spot(self, spot: ParkingSpot) -> None:
        if spot.floor_number != self.floor_number:
            raise ValueError(f"Spot floor {spot.floor_number} does not match floor {self.floor_number}")
        with self._lock:
            self._spots_by_type[spot.spot_type].append(spot)
            # Keep nearest spots first for deterministic nearest-entry assignment.
            self._spots_by_type[spot.spot_type].sort(key=lambda s: s.distance_from_entry)
        self._publisher.register_spot(self.floor_number, spot.spot_type, spot.is_free)

    def find_and_assign_spot(self, vehicle: Vehicle, spot_type: SpotType) -> Optional[ParkingSpot]:
        with self._lock:
            candidates = list(self._spots_by_type.get(spot_type, ()))

        for spot in candidates:
            # Atomic check-and-assign inside ParkingSpot._lock prevents double booking.
            if spot.try_assign_vehicle(vehicle):
                self._publisher.update_availability(self.floor_number, spot_type, -1)
                return spot
        return None

    def release_spot(self, spot: ParkingSpot) -> bool:
        if spot.release_vehicle():
            self._publisher.update_availability(self.floor_number, spot.spot_type, +1)
            return True
        return False
