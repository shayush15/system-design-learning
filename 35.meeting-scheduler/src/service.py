import threading
from datetime import datetime
from models import Meeting, MeetingRoom, TimeSlot


class MeetingScheduler:
    def __init__(self):
        self._lock = threading.Lock()
        self._rooms: dict[str, MeetingRoom] = {}
        self._meetings: dict[str, Meeting] = {}

    def add_room(self, room_id: str, capacity: int) -> None:
        with self._lock:
            self._rooms[room_id] = MeetingRoom(room_id=room_id, capacity=capacity)

    def schedule(
        self,
        title: str,
        organizer: str,
        attendees: list[str],
        start: datetime,
        end: datetime,
    ) -> Meeting:
        if end <= start:
            raise ValueError("end must be after start")
        slot = TimeSlot(start, end)
        required_cap = len(set(attendees) | {organizer})

        with self._lock:
            # Pick smallest fitting free room (best-fit minimizes wasted large rooms)
            candidates = sorted(
                (r for r in self._rooms.values() if r.capacity >= required_cap),
                key=lambda r: r.capacity,
            )
            for room in candidates:
                if not any(existing.overlaps(slot) for existing, _ in room.booked_slots):
                    mtg = Meeting(title, room.room_id, organizer, tuple(attendees), slot)
                    room.booked_slots.append((slot, mtg.meeting_id))
                    self._meetings[mtg.meeting_id] = mtg
                    return mtg
            raise RuntimeError("No available room fits the requested time and capacity")

    def cancel_meeting(self, meeting_id: str) -> None:
        with self._lock:
            mtg = self._meetings.pop(meeting_id, None)
            if not mtg:
                raise ValueError("Meeting not found")
            room = self._rooms[mtg.room_id]
            room.booked_slots = [(s, mid) for s, mid in room.booked_slots if mid != meeting_id]
