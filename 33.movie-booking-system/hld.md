# Movie Booking System — High-Level Design (HLD)

## 1. Problem Statement & Capacity
Design a ticket booking system (BookMyShow / Fandango) handling blockbuster opening-day spikes where thousands of users race for the same seats.
- **Peak:** 50K seat-map reads/sec (served from Redis), ~5K concurrent seat-lock attempts/sec.

## 2. High-Level Architecture
```mermaid
graph TD
    Client[React Seat Map UI] -->|REST + SSE Seat Updates| GW[API Gateway]
    GW --> BookSvc[Booking Service]
    BookSvc -->|1. Redis Seat Lock TTL 10m| Redis[(Redis Cluster)]
    BookSvc -->|2. ACID Confirm| DB[(PostgreSQL)]
    BookSvc -->|3. Charge| Pay[Payment Gateway]
    BookSvc -.->|SeatLocked / Booked| PubSub[Redis PubSub -> SSE Seat Map]
```

## 3. Deep Dives & Failure Modes
1. **Two-Phase Seat Lock (Redis TTL + DB Unique Constraint):**
   - Phase 1: `SET seat:{show_id}:{seat_id} user_id NX PX 600000` (10 min hold while user pays).
   - Phase 2: On payment success, DB transaction inserts `bookings` + `show_seats` with `UNIQUE(show_id, seat_id) WHERE status = 'BOOKED'` — **double safety**!
2. **All-or-Nothing Group Lock:** Lock multiple selected seats in sorted `seat_id` order (prevents deadlocks!) or via one Redis Lua script; if any seat is taken, release all acquired locks immediately.
3. **React Seat Map UX:** Countdown timer (`9:59` hold expiry), live SSE greying-out of newly locked seats, and instant recovery if hold expires.
