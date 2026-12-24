from enum import Enum


class Direction(str, Enum):
    UP = "UP"
    DOWN = "DOWN"
    IDLE = "IDLE"


class CarStateType(str, Enum):
    IDLE = "IDLE"
    MOVING_UP = "MOVING_UP"
    MOVING_DOWN = "MOVING_DOWN"
    DOOR_OPEN = "DOOR_OPEN"
    MAINTENANCE = "MAINTENANCE"


class RequestSource(str, Enum):
    INTERNAL = "INTERNAL"
    EXTERNAL = "EXTERNAL"


class ElevatorError(Exception):
    """Base domain exception for elevator system."""


class InvalidFloorError(ElevatorError):
    """Raised when requested floor is outside building bounds."""


class NoAvailableCarError(ElevatorError):
    """Raised when no operational elevator car can serve the request."""


class CarInMaintenanceError(ElevatorError):
    """Raised when attempting to operate a car in maintenance mode."""
