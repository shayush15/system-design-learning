import os
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(__file__))

from controller import IntersectionController
from enums import DirectionAxis, PedestrianSignal, PhaseType, SignalColor
from models import PhaseConfig
from observers import RecordingSignalObserver


class TestTrafficControlSystem(unittest.TestCase):
    def setUp(self) -> None:
        self.obs = RecordingSignalObserver()
        self.cfg = PhaseConfig(
            ns_green_sec=5,
            ew_green_sec=5,
            yellow_sec=2,
            pedestrian_walk_sec=3,
        )
        self.ctrl = IntersectionController("INT-1", config=self.cfg, observers=[self.obs])

    def _assert_safety_invariants(self) -> None:
        for snap in self.obs.history:
            both_active = (
                snap.ns_signal in {SignalColor.GREEN, SignalColor.YELLOW}
                and snap.ew_signal in {SignalColor.GREEN, SignalColor.YELLOW}
            )
            self.assertFalse(both_active, f"Conflicting active signals: {snap}")
            if snap.ped_signal == PedestrianSignal.WALK:
                self.assertEqual(snap.ns_signal, SignalColor.RED)
                self.assertEqual(snap.ew_signal, SignalColor.RED)

    def test_standard_cycle_and_safety_invariants(self) -> None:
        self.assertEqual(self.ctrl.snapshot().phase, PhaseType.NS_GREEN)
        self.ctrl.tick(5)
        self.assertEqual(self.ctrl.snapshot().phase, PhaseType.NS_YELLOW)
        self.ctrl.tick(2)
        self.assertEqual(self.ctrl.snapshot().phase, PhaseType.EW_GREEN)
        self.ctrl.tick(5)
        self.assertEqual(self.ctrl.snapshot().phase, PhaseType.EW_YELLOW)
        self.ctrl.tick(2)
        self.assertEqual(self.ctrl.snapshot().phase, PhaseType.NS_GREEN)
        self._assert_safety_invariants()

    def test_pedestrian_walk_latch_and_all_red(self) -> None:
        self.ctrl.request_pedestrian_walk()
        self.ctrl.tick(7)  # 5s NS_GREEN + 2s NS_YELLOW -> PEDESTRIAN_WALK
        snap = self.ctrl.snapshot()
        self.assertEqual(snap.phase, PhaseType.PEDESTRIAN_WALK)
        self.assertEqual(snap.ns_signal, SignalColor.RED)
        self.assertEqual(snap.ew_signal, SignalColor.RED)
        self.assertEqual(snap.ped_signal, PedestrianSignal.WALK)

        self.ctrl.tick(3)
        self.assertEqual(self.ctrl.snapshot().phase, PhaseType.EW_GREEN)
        self._assert_safety_invariants()

    def test_emergency_override_forces_yellow_clearance_then_preempts(self) -> None:
        # Advance into EW_GREEN
        self.ctrl.tick(7)
        self.assertEqual(self.ctrl.snapshot().phase, PhaseType.EW_GREEN)

        # Trigger NS emergency -> must go EW_YELLOW first
        self.ctrl.trigger_emergency(DirectionAxis.NORTH_SOUTH)
        self.assertEqual(self.ctrl.snapshot().phase, PhaseType.EW_YELLOW)

        # After yellow clearance -> EMERGENCY_OVERRIDE with NS=GREEN
        self.ctrl.tick(2)
        snap = self.ctrl.snapshot()
        self.assertEqual(snap.phase, PhaseType.EMERGENCY_OVERRIDE)
        self.assertTrue(snap.emergency_active)
        self.assertEqual(snap.ns_signal, SignalColor.GREEN)
        self.assertEqual(snap.ew_signal, SignalColor.RED)

        # Remains in emergency until cleared
        self.ctrl.tick(10)
        self.assertEqual(self.ctrl.snapshot().phase, PhaseType.EMERGENCY_OVERRIDE)

        self.ctrl.clear_emergency()
        self.assertEqual(self.ctrl.snapshot().phase, PhaseType.NS_YELLOW)
        self._assert_safety_invariants()

    def test_invalid_phase_config_raises(self) -> None:
        with self.assertRaises(ValueError):
            PhaseConfig(ns_green_sec=0)

    def test_concurrent_ticks_and_pedestrian_requests(self) -> None:
        def worker(i: int) -> None:
            if i % 3 == 0:
                self.ctrl.request_pedestrian_walk()
            self.ctrl.tick(1)

        with ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(worker, range(30)))

        self._assert_safety_invariants()


if __name__ == "__main__":
    unittest.main()
