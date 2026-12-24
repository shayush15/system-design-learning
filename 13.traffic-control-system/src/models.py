from dataclasses import dataclass, field
from datetime import datetime, timezone

from enums import PedestrianSignal, PhaseType, SignalColor


@dataclass(frozen=True)
class PhaseConfig:
    ns_green_sec: int = 10
    ew_green_sec: int = 10
    yellow_sec: int = 3
    pedestrian_walk_sec: int = 5

    def __post_init__(self) -> None:
        for name, val in (
            ("ns_green_sec", self.ns_green_sec),
            ("ew_green_sec", self.ew_green_sec),
            ("yellow_sec", self.yellow_sec),
            ("pedestrian_walk_sec", self.pedestrian_walk_sec),
        ):
            if val < 1:
                raise ValueError(f"{name} must be >= 1 second, got {val}")


@dataclass(frozen=True)
class IntersectionSnapshot:
    intersection_id: str
    phase: PhaseType
    ns_signal: SignalColor
    ew_signal: SignalColor
    ped_signal: PedestrianSignal
    elapsed_in_phase_sec: int
    pedestrian_queued: bool
    emergency_active: bool
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
