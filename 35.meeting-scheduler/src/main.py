from datetime import datetime, timedelta, timezone
from service import MeetingScheduler


def run_demo() -> None:
    print("=== Meeting Scheduler Simulation ===")
    sched = MeetingScheduler()
    sched.add_room("Room-Small", 4)
    sched.add_room("Room-Large", 12)
    t0 = datetime.now(timezone.utc)
    m = sched.schedule("System Design Review", "Alice", ["Bob", "Carol"], t0, t0 + timedelta(hours=1))
    print(f"Booked {m.room_id} for '{m.title}'")


if __name__ == "__main__":
    run_demo()
