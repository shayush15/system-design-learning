# Amazon — High-Level Design (HLD)

## 1. Problem Statement & Capacity
Design a global e-commerce marketplace handling product catalog browsing, search, cart, checkout orchestration, and order tracking.
- **100M DAU**, read:write **100:1** (~100K catalog/search QPS, ~1K–5K checkout TPS during Prime Day).

## 2. High-Level Architecture
```mermaid
graph TD
    Client[React Storefront] -->|CDN / Edge| Catalog[Catalog + OpenSearch]
    Client -->|POST /checkout + Idempotency-Key| GW[API Gateway]
    GW --> OrderSvc[Order Saga Orchestrator]
    OrderSvc -->|1. Reserve Stock| InvSvc[Inventory Service]
    OrderSvc -->|2. Charge| PaySvc[Payment Service]
    OrderSvc -->|Persist| DB[(PostgreSQL - Orders)]
    OrderSvc -.-> Outbox[Outbox -> Kafka -> Shipping & Notifications]
```

## 3. Deep Dives & Failure Modes
1. **Checkout Saga (Compensating Transactions):** If `Inventory.reserve()` succeeds but `Payment.charge()` fails, the orchestrator **must** run `Inventory.release()` so stock is never leaked.
2. **Idempotent Checkout:** Keyed by `order_idempotency_key` so retries never create duplicate orders or charges.
3. **Catalog CQRS:** Write product metadata to Postgres/DynamoDB; project asynchronously via CDC into OpenSearch + Redis for sub-50ms browsing.
