# Amazon Locker — High-Level Design (HLD)

## 1. Problem Statement & Capacity
Design a self-service parcel locker network: courier drops package into smallest fitting compartment, customer receives 6-digit OTP, and picks up within 3 days (else return-to-sender).
- **100K locker locations × 50 compartments = 5M compartments**, ~2M pickups/day (~25 avg / ~200 peak QPS).

## 2. High-Level Architecture
```mermaid
graph TD
    Kiosk[Locker Kiosk Touchscreen] -->|REST + Offline Cache| GW[API Gateway]
    GW --> LockerSvc[Locker Service]
    LockerSvc -->|FOR UPDATE SKIP LOCKED| DB[(PostgreSQL)]
    LockerSvc -.-> Outbox[Outbox -> Notification Worker -> SMS/Email OTP]
    Reaper[TTL Expiry Sweeper] -->|Expired > 72h| DB
```

## 3. Deep Dives & Failure Modes
1. **Hash OTPs (Never Store Plaintext):** Store `HMAC-SHA256(otp, salt)` with max 5 attempts before locking compartment.
2. **Smallest-Fitting Compartment Fallback:** Try `SMALL → MEDIUM → LARGE` atomically using `FOR UPDATE SKIP LOCKED`.
3. **Offline Kiosk Sync:** Kiosk caches active `(compartment_id, otp_hash, expires_at)` locally so customer pickup works even if cellular WAN drops!
