import threading
from typing import List, Optional

from enums import DirectionAxis, PhaseType
from models import IntersectionSnapshot, PhaseConfig
from observers import SignalObserver
from states import (
    EastWestYellowState,
    EmergencyOverrideState,
    IntersectionState,
    NorthSouthGreenState,
    NorthSouthYellowState,
)


class IntersectionController:
    """Thread-safe 4-way intersection controller with PedestrianWalk & EmergencyOverride."""

    def __init__(
        self,
        intersection_id: str,
        config: Optional[PhaseConfig] = None,
        observers: Optional[List[SignalObserver]] = None,
    ) -> None:
        self.intersection_id = intersection_id
        self._config = config or PhaseConfig()
        self._observers: List[SignalObserver] = list(observers or [])
        self._lock = threading.RLock()

        self._state: IntersectionState = NorthSouthGreenState()
        self._elapsed_sec: int = 0
        self._pedestrian_requested: bool = False
        self._pending_emergency_axis: Optional[DirectionAxis] = None
        self._notify()

    def add_observer(self, observer: SignalObserver) -> None:
        with self._lock:
            self._observers.append(observer)

    def update_config(self, config: PhaseConfig) -> None:
        with self._lock:
            self._config = config

    def request_pedestrian_walk(self) -> None:
        with self._lock:
            self._pedestrian_requested = True

    def consume_pedestrian_request(self) -> bool:
        if self._pedestrian_requested:
            self._pedestrian_requested = False
            return True
        return False

    def trigger_emergency(self, axis: DirectionAxis) -> None:
        """Preempt intersection for an emergency vehicle with safe yellow clearance if needed."""
        with self._lock:
            if (
                axis == DirectionAxis.NORTH_SOUTH
                and self._state.phase_type == PhaseType.EW_GREEN
            ):
                # Force safe yellow clearance on EW before granting NS emergency green
                self._pending_emergency_axis = axis
                self._transition_to(EastWestYellowState())
                return
            if (
                axis == DirectionAxis.EAST_WEST
                and self._state.phase_type == PhaseType.NS_GREEN
            ):
                self._pending_emergency_axis = axis
                self._transition_to(NorthSouthYellowState())
                return

            self._pending_emergency_axis = None
            self._transition_to(EmergencyOverrideState(axis))

    def clear_emergency(self) -> None:
        with self._lock:
            self._pending_emergency_axis = None
            if self._state.phase_type == PhaseType.EMERGENCY_OVERRIDE:
                self._transition_to(self._state.next_state(self))

    def tick(self, seconds: int = 1) -> IntersectionSnapshot:
        if seconds < 0:
            raise ValueError("seconds must be non-negative.")
        with self._lock:
            for _ in range(seconds):
                self._elapsed_sec += 1
                phase_dur = self._state.duration(self._config)
                if phase_dur is not None and self._elapsed_sec >= phase_dur:
                    if self._pending_emergency_axis is not None:
                        axis = self._pending_emergency_axis
                        self._pending_emergency_axis = None
                        self._transition_to(EmergencyOverrideState(axis))
                    else:
                        self._transition_to(self._state.next_state(self))
            return self.snapshot()

    def _transition_to(self, new_state: IntersectionState) -> None:
        self._state = new_state
        self._elapsed_sec = 0
        self._notify()

    def snapshot(self) -> IntersectionSnapshot:
        with self._lock:
            return IntersectionSnapshot(
                intersection_id=self.intersection_id,
                phase=self._state.phase_type,
                ns_signal=self._state.ns_signal,
                ew_signal=self._state.ew_signal,
                ped_signal=self._state.ped_signal,
                elapsed_in_phase_sec=self._elapsed_sec,
                pedestrian_queued=self._pedestrian_requested,
                emergency_active=(
                    self._state.phase_type == PhaseType.EMERGENCY_OVERRIDE
                ),
            )

    def _notify(self) -> None:
        snap = self.snapshot()
        for obs in self._observers:
            obs.on_signal_change(snap)
