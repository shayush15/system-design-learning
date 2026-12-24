# Car Rental System — High-Level Design (HLD)

## 1. Problem Statement & Capacity
Design a multi-branch vehicle rental platform (Hertz / Zoomcar) supporting vehicle search by location/dates, conflict-free reservations, pickup/return inspection, and billing.
- **500K fleet vehicles**, **200K rentals/day**, strong **CP** consistency on vehicle date-range reservations.

## 2. High-Level Architecture & Deep Dives
```mermaid
graph TD
    Client[React Booking UI] --> GW[API Gateway]
    GW --> RentalSvc[Rental Service]
    RentalSvc -->|TSTZRANGE + EXCLUDE USING gist| DB[(PostgreSQL)]
    RentalSvc -->|Search Availability Cache| Redis[(Redis)]
```
1. **Zero Double-Booking:** `EXCLUDE USING gist (vehicle_id WITH =, rental_period WITH &&) WHERE (status IN ('CONFIRMED', 'ACTIVE'))` enforces interval non-overlap at the Postgres layer.
2. **Late Return Buffer:** Add a configurable 2-hour turnaround/cleaning buffer between consecutive rentals (`end_time + 2h`).
