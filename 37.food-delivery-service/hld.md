# Online Food Delivery Service — High-Level Design (HLD)

## 1. Problem Statement & Capacity
Design a 3-sided marketplace (Customer, Restaurant, Courier) supporting menu discovery, order placement, courier dispatch, and real-time GPS tracking.
- **20M DAU**, **5M orders/day** (~60 avg / ~400 peak orders/sec); **500K active couriers** pinging GPS every 5s = **100K GPS writes/sec** (stored in Redis Geo / Cassandra, not Postgres!).

## 2. High-Level Architecture
```mermaid
graph TD
    Cust[Customer React App] -->|REST + SSE| GW[API Gateway]
    Courier[Courier App] -->|GPS Ping 5s| LocSvc[Location Service -> Redis GEO]
    GW --> OrdSvc[Order & Dispatch Service]
    OrdSvc -->|ACID + Outbox| DB[(PostgreSQL)]
    Outbox --> Kafka[Kafka]
    Kafka --> Dispatch[Courier Matching Worker]
    Dispatch -->|Geo Radius Search| LocSvc
```

## 3. Deep Dives & Failure Modes
1. **Just-in-Time Dispatch:** Dispatch courier when restaurant marks `PREPARING` (using predicted prep time) rather than at `PLACED` so food doesn't sit cold and couriers don't wait idle.
2. **Courier Offer Timeout & Re-dispatch:** Offer order to nearest courier with 15s TTL; if rejected/timed out, fall back to next-nearest courier.
3. **React Live Tracker:** SSE/WebSocket updates order status timeline + smoothly interpolates courier marker on map.
