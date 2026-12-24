from enum import Enum


class DirectionAxis(str, Enum):
    NORTH_SOUTH = "NORTH_SOUTH"
    EAST_WEST = "EAST_WEST"


class SignalColor(str, Enum):
    RED = "RED"
    YELLOW = "YELLOW"
    GREEN = "GREEN"


class PedestrianSignal(str, Enum):
    DONT_WALK = "DONT_WALK"
    WALK = "WALK"


class PhaseType(str, Enum):
    NS_GREEN = "NS_GREEN"
    NS_YELLOW = "NS_YELLOW"
    EW_GREEN = "EW_GREEN"
    EW_YELLOW = "EW_YELLOW"
    PEDESTRIAN_WALK = "PEDESTRIAN_WALK"
    EMERGENCY_OVERRIDE = "EMERGENCY_OVERRIDE"


class TrafficControlError(Exception):
    """Base exception for traffic control system."""


class InvalidConfigError(TrafficControlError):
    """Raised when signal phase durations are invalid."""
