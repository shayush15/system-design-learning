# Meeting Scheduler — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class MeetingScheduler {
        +schedule(title, organizer, attendees, start, end) Meeting
        +cancel_meeting(meeting_id)
    }
    class MeetingRoom {
        +str room_id
        +int capacity
        +is_available(start, end) bool
    }
    MeetingScheduler *-- MeetingRoom : books
```

## 2. Runnable Code Layout (`35.meeting-scheduler/src/`)
- [`src/models.py`](src/models.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_scheduler.py`](src/test_scheduler.py)
