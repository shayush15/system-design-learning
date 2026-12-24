from enum import Enum


class ExtraType(Enum):
    NONE = "NONE"
    WIDE = "WIDE"
    NO_BALL = "NO_BALL"
    BYE = "BYE"


class MatchStatus(Enum):
    LIVE = "LIVE"
    COMPLETED = "COMPLETED"
