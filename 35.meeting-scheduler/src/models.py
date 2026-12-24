import uuid
from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class TimeSlot:
    start: datetime
    end: datetime

    def overlaps(self, other: "TimeSlot") -> bool:
        return self.start < other.end and self.end > other.start


@dataclass
class MeetingRoom:
    room_id: str
    capacity: int
    booked_slots: list[tuple[TimeSlot, str]] = field(default_factory=list)


@dataclass(frozen=True)
class Meeting:
    title: str
    room_id: str
    organizer: str
    attendees: tuple[str, ...]
    slot: TimeSlot
    meeting_id: str = field(default_factory=lambda: f"mtg_{uuid.uuid4().hex[:8]}")
