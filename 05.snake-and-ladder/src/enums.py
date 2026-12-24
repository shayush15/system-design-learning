from enum import Enum


class JumpType(Enum):
    """Direction of a board jump."""

    LADDER = "LADDER"
    SNAKE = "SNAKE"


class GameStatus(Enum):
    """Lifecycle status of a Snake and Ladder match."""

    IN_PROGRESS = "IN_PROGRESS"
    FINISHED = "FINISHED"


class OvershootRule(Enum):
    """Behavior when a dice roll exceeds the final square."""

    EXACT_ROLL = "EXACT_ROLL"
    BOUNCE_BACK = "BOUNCE_BACK"
