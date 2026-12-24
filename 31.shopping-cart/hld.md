# Shopping Cart — High-Level Design (HLD)

## 1. Problem Statement & Capacity
Design a high-throughput shopping cart supporting add/update/remove items, anonymous guest carts, login cart merge, dynamic promo codes, and price re-validation at checkout.
- **50M DAU**, **5K–20K QPS** cart reads/updates → **Redis Hash** (`cart:{user_id}` with 30-day TTL) + async snapshot to DynamoDB/Postgres.

## 2. High-Level Architecture
```mermaid
graph TD
    Client[React Storefront] -->|REST| GW[API Gateway]
    GW --> CartSvc[Cart Service]
    CartSvc -->|HSET / HGETALL| Redis[(Redis Cluster)]
    CartSvc -->|Fetch Live Prices| Catalog[Catalog / Pricing Service]
```

## 3. Deep Dives & Failure Modes
1. **Never Trust Stored Cart Prices:** Re-fetch live SKU prices & inventory availability when viewing cart or checking out (warn user if price changed since adding!).
2. **Guest → Authenticated Merge:** On login, union guest cart SKUs into user cart (sum quantities capped at `max_per_order`) and delete guest key.
3. **React UX:** Optimistic quantity +/- stepper with debounced `PATCH` and instant promo-code validation feedback.
