from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Optional

from enums import DirectionAxis, PedestrianSignal, PhaseType, SignalColor
from models import PhaseConfig

if TYPE_CHECKING:
    from controller import IntersectionController


class IntersectionState(ABC):
    phase_type: PhaseType
    ns_signal: SignalColor
    ew_signal: SignalColor
    ped_signal: PedestrianSignal

    @abstractmethod
    def duration(self, config: PhaseConfig) -> Optional[int]:
        """Return phase duration in seconds, or None if indefinite (e.g. emergency)."""

    @abstractmethod
    def next_state(self, ctx: "IntersectionController") -> "IntersectionState":
        pass


class NorthSouthGreenState(IntersectionState):
    phase_type = PhaseType.NS_GREEN
    ns_signal = SignalColor.GREEN
    ew_signal = SignalColor.RED
    ped_signal = PedestrianSignal.DONT_WALK

    def duration(self, config: PhaseConfig) -> int:
        return config.ns_green_sec

    def next_state(self, ctx: "IntersectionController") -> IntersectionState:
        return NorthSouthYellowState()


class NorthSouthYellowState(IntersectionState):
    phase_type = PhaseType.NS_YELLOW
    ns_signal = SignalColor.YELLOW
    ew_signal = SignalColor.RED
    ped_signal = PedestrianSignal.DONT_WALK

    def duration(self, config: PhaseConfig) -> int:
        return config.yellow_sec

    def next_state(self, ctx: "IntersectionController") -> IntersectionState:
        if ctx.consume_pedestrian_request():
            return PedestrianWalkState(resume_to=DirectionAxis.EAST_WEST)
        return EastWestGreenState()


class EastWestGreenState(IntersectionState):
    phase_type = PhaseType.EW_GREEN
    ns_signal = SignalColor.RED
    ew_signal = SignalColor.GREEN
    ped_signal = PedestrianSignal.DONT_WALK

    def duration(self, config: PhaseConfig) -> int:
        return config.ew_green_sec

    def next_state(self, ctx: "IntersectionController") -> IntersectionState:
        return EastWestYellowState()


class EastWestYellowState(IntersectionState):
    phase_type = PhaseType.EW_YELLOW
    ns_signal = SignalColor.RED
    ew_signal = SignalColor.YELLOW
    ped_signal = PedestrianSignal.DONT_WALK

    def duration(self, config: PhaseConfig) -> int:
        return config.yellow_sec

    def next_state(self, ctx: "IntersectionController") -> IntersectionState:
        if ctx.consume_pedestrian_request():
            return PedestrianWalkState(resume_to=DirectionAxis.NORTH_SOUTH)
        return NorthSouthGreenState()


class PedestrianWalkState(IntersectionState):
    phase_type = PhaseType.PEDESTRIAN_WALK
    ns_signal = SignalColor.RED
    ew_signal = SignalColor.RED
    ped_signal = PedestrianSignal.WALK

    def __init__(self, resume_to: DirectionAxis = DirectionAxis.NORTH_SOUTH) -> None:
        self._resume_to = resume_to

    def duration(self, config: PhaseConfig) -> int:
        return config.pedestrian_walk_sec

    def next_state(self, ctx: "IntersectionController") -> IntersectionState:
        if self._resume_to == DirectionAxis.EAST_WEST:
            return EastWestGreenState()
        return NorthSouthGreenState()


class EmergencyOverrideState(IntersectionState):
    phase_type = PhaseType.EMERGENCY_OVERRIDE
    ped_signal = PedestrianSignal.DONT_WALK

    def __init__(self, axis: DirectionAxis) -> None:
        self.axis = axis
        if axis == DirectionAxis.NORTH_SOUTH:
            self.ns_signal = SignalColor.GREEN
            self.ew_signal = SignalColor.RED
        else:
            self.ns_signal = SignalColor.RED
            self.ew_signal = SignalColor.GREEN

    def duration(self, config: PhaseConfig) -> Optional[int]:
        return None  # Held until explicit clear_emergency()

    def next_state(self, ctx: "IntersectionController") -> IntersectionState:
        if self.axis == DirectionAxis.NORTH_SOUTH:
            return NorthSouthYellowState()
        return EastWestYellowState()
