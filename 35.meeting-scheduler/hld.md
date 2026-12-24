# Meeting Scheduler — High-Level Design (HLD)

## 1. Problem Statement & Deep Dives
Design an enterprise calendar & meeting room scheduler (Google Calendar / Outlook) handling room availability, recurring meetings, and conflict-free booking.
- **Interval Tree / `TSTZRANGE` + `EXCLUDE USING gist`:** Guarantees zero double-booked rooms across concurrent organizers.
- **Recurring Meetings:** Store RRULE + start time; materialize exceptions (`cancelled_instances`, `modified_instances`) separately instead of expanding infinite rows!
- **Notifications:** Transactional Outbox → Email/Slack calendar invites.
