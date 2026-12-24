import os
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(__file__))

from car import ElevatorCar
from dispatcher import ElevatorDispatcher
from enums import (
    CarInMaintenanceError,
    CarStateType,
    Direction,
    InvalidFloorError,
    NoAvailableCarError,
)
from observers import RecordingDisplayObserver
from strategies import LookStrategy, NearestCarStrategy, ScanStrategy


class TestElevatorSystem(unittest.TestCase):
    def setUp(self) -> None:
        self.obs = RecordingDisplayObserver()
        self.car1 = ElevatorCar("CAR-1", min_floor=0, max_floor=10, initial_floor=0)
        self.car2 = ElevatorCar("CAR-2", min_floor=0, max_floor=10, initial_floor=8)
        self.car1.add_observer(self.obs)
        self.car2.add_observer(self.obs)
        self.dispatcher = ElevatorDispatcher([self.car1, self.car2], LookStrategy())

    def test_external_and_internal_requests_reach_idle(self) -> None:
        assigned = self.dispatcher.request_external(3, Direction.UP)
        self.assertEqual(assigned, "CAR-1")
        self.dispatcher.request_internal("CAR-1", 5)

        self.dispatcher.run_until_idle()
        self.assertEqual(self.car1.current_floor, 5)
        self.assertEqual(self.car1.state, CarStateType.IDLE)
        self.assertGreater(len(self.obs.events), 0)

    def test_look_vs_nearest_strategy(self) -> None:
        # Move CAR-1 UP toward floor 6
        self.dispatcher.request_internal("CAR-1", 6)
        self.dispatcher.step_all()  # floor 1, moving UP

        # CAR-1 is at 1 moving UP; CAR-2 is IDLE at 8. Request at 4 UP -> CAR-1 (cost 3) vs CAR-2 (cost 4)
        chosen = self.dispatcher.request_external(4, Direction.UP)
        self.assertEqual(chosen, "CAR-1")

        # Swap to ScanStrategy and verify it selects a valid car
        self.dispatcher.set_strategy(ScanStrategy(0, 10))
        chosen_scan = self.dispatcher.request_external(9, Direction.DOWN)
        self.assertEqual(chosen_scan, "CAR-2")

    def test_maintenance_excludes_car_and_all_maintenance_raises(self) -> None:
        self.dispatcher.set_maintenance("CAR-1", True)
        with self.assertRaises(CarInMaintenanceError):
            self.dispatcher.request_internal("CAR-1", 4)

        chosen = self.dispatcher.request_external(1, Direction.UP)
        self.assertEqual(chosen, "CAR-2")

        self.dispatcher.set_maintenance("CAR-2", True)
        with self.assertRaises(NoAvailableCarError):
            self.dispatcher.request_external(2, Direction.UP)

    def test_invalid_floor_raises(self) -> None:
        with self.assertRaises(InvalidFloorError):
            self.dispatcher.request_internal("CAR-1", 99)

    def test_concurrent_external_requests_thread_safe(self) -> None:
        self.dispatcher.set_strategy(NearestCarStrategy())

        def submit(floor: int) -> str:
            return self.dispatcher.request_external(floor % 10, Direction.UP)

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(submit, range(20)))

        self.assertEqual(len(results), 20)
        self.dispatcher.run_until_idle()
        for snap in self.dispatcher.snapshots():
            self.assertEqual(snap.state, CarStateType.IDLE)


if __name__ == "__main__":
    unittest.main()
