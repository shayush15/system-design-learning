# Rate Limiter - High-Level Design (HLD)

## 1. Overview & Objectives
A rate limiter controls the rate of traffic sent by a client or service, restricting request volume over a given timeframe (e.g., 10 req/sec) to prevent DDoS attacks, manage costs, and protect backend services.

---

## 2. Requirements

### Functional Requirements
- **Accurate Throttling:** Throttle requests based on configurations (per user, IP, API key, endpoint).
- **Clear Feedback:** Return `HTTP 429 Too Many Requests` when limits are breached.
- **Response Headers:** Provide standard rate limit status headers (`X-Ratelimit-Remaining`, `X-Ratelimit-Limit`, `X-Ratelimit-Retry-After`).

### Non-Functional Requirements
- **Low Latency:** Add minimal overhead (< 5ms) to API response times.
- **High Availability:** Fail-open gracefully if the rate-limiting engine experiences downtime.
- **Distributed Synchronization:** Synchronize state across a cluster of API gateways.

---

## 3. Architecture & Diagram

```mermaid
graph TD
    Client -->|HTTP Request| LB[Load Balancer]
    LB -->|Forward Request| GW[API Gateway / Middleware]
    subgraph Rate Limiting System
        GW -->|Check Limit| Engine[Rate Limiter Engine]
        Engine -->|Read/Write Counters| Redis[(Redis Cluster)]
    end
    GW -->|Allowed| Microservice[Core Microservices]
    GW -->|Rate Limited 429| Client
```

---

## 4. Technology Choices & Justification
- **Redis (In-Memory Data Store):**
  - *Why:* Rate limiting requires sub-millisecond lookups and atomic counter increments (`INCR`, `EXPIRE`) across distributed nodes. Redis provides ultra-fast in-memory operations and built-in TTL support for automatic window expiration.
- **API Gateway Middleware:**
  - *Why:* Intercepts requests at the edge before they hit internal microservices, saving backend compute resources from processing unauthorized or throttled traffic.

---

## 5. How Requirements (FR & NFR) are Satisfied

### Satisfying Functional Requirements
- **Accurate Throttling:** Handled by evaluating incoming keys against Redis-backed algorithm rules (Token Bucket / Sliding Window).
- **Clear Feedback & Headers:** Middleware inspects evaluation results and returns HTTP 429 with required rate-limit status headers.

### Satisfying Non-Functional Requirements
- **Low Latency (< 5ms):** In-memory Redis lookups ensure lightning-fast evaluation speeds.
- **High Availability:** Configured with fail-open error handling so API traffic is not blocked if Redis is temporarily unreachable.
