# Ride Hailing Service (Uber) — High-Level Design (HLD)

## 1. Problem Statement & Capacity
Design a real-time ride-matching platform connecting riders and drivers with live GPS updates, ETA matching, and dynamic surge pricing.
- **20M DAU**, **1M active drivers** sending GPS every 4s = **250K location writes/sec** → **Redis Geo / H3 Hexagonal Grid** in memory.

## 2. High-Level Architecture
```mermaid
graph TD
    Rider[Rider App - React] <-->|WSS| WSGW[WebSocket Gateway]
    Driver[Driver App] -->|GPS 4s| LocSvc[Location Service - H3 / Redis GEO]
    WSGW --> TripSvc[Trip & Dispatch Service]
    TripSvc -->|Query Nearby Drivers| LocSvc
    TripSvc -->|ACID Trip State| DB[(PostgreSQL)]
    TripSvc -.->|Outbox: TripEvents| Kafka[Kafka -> Pricing & ETA]
```

## 3. Deep Dives & Failure Modes
1. **H3 / Geohash Indexing:** Index drivers by Uber H3 hexagonal cells so `kRing(rider_cell, k)` finds nearby drivers in O(1) without scanning all drivers.
2. **Atomic Driver Lock on Match:** Acquire short-lived Redis lock `SET driver_lock:{id} trip_id NX PX 15000` so two nearby riders never match the same driver simultaneously!
3. **Dynamic Surge Pricing:** Compute supply/demand ratio per H3 cell every 1 min; lock the quoted `fare_estimate` + `surge_multiplier` at ride request time.
