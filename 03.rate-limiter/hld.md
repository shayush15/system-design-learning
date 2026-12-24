# Distributed Rate Limiter — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design a distributed rate limiter protecting backend microservices and enforcing per-tier API quotas at the API Gateway layer.

**Clarifying questions to ask first:**
- Client-side, server-side, or API Gateway? → **API Gateway middleware** (stops abusive traffic before touching microservices).
- Scope of limits? → Per `user_id`, API key, IP, and endpoint + tier (`FREE`, `PRO`, `ENTERPRISE`).
- Multi-region deployment? → **Yes** (discuss sticky routing vs async global sync tradeoff!).
- Latency budget & failure stance? → **< 5 ms p99 overhead**; **fail-open** for availability on general APIs, **fail-closed** for sensitive endpoints (login, OTP, payments).

---

## 2. Back-of-the-Envelope Capacity Estimation
Assume **10M DAU**, **1B API requests/day**:
- **Avg QPS:** `1B / 86,400 ≈ 11,500 QPS` | **Peak (5×):** `~60,000 QPS`.
- **Redis RAM (Sliding Window Counter / Token Bucket):**
  - `10M` active keys × `~100 B` (key + counters + TTL overhead) ≈ **~1 GB RAM** (fits comfortably in a small Redis Cluster with replicas).
- **Why algorithm choice impacts RAM:**
  - `Sliding Window Log` storing 100 timestamps/user × `10M` users = `1B` entries × ~16 B ≈ **16 GB+** (expensive!).
  - `Sliding Window Counter` / `Token Bucket` = **O(1) memory per key** (~100 B).

---

## 3. Algorithm Comparison Matrix

| Algorithm | Memory / Key | Burst Behavior | Boundary Problem | Accuracy | Best Use Case |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Token Bucket** | **O(1)** (`tokens`, `last_ts`) | Allows controlled bursts up to capacity | None | High | General public APIs (AWS, Stripe) |
| **Leaky Bucket** | **O(1)** (`water`, `last_ts`) | Smooths output to constant rate | None | High | Downstream traffic shaping, queues |
| **Fixed Window Counter** | **O(1)** (single integer) | Up to **2×** limit across window edge | **Yes** (severe) | Low–Medium | Simple, coarse quotas |
| **Sliding Window Log** | **O(N)** (timestamps sorted set) | Strict enforcement | None | Exact | Low-volume critical endpoints (OTP/login) |
| **Sliding Window Counter** | **O(1)** (2 integers) | Smooth weighted average | Minimal (~0.003% error) | Very High | Best balance of RAM & accuracy (Cloudflare) |

> **Senior answer:** *"I default to **Token Bucket** when controlled bursts improve UX, or **Sliding Window Counter** when I want strict smooth quotas with O(1) Redis memory."*

---

## 4. High-Level Architecture

```mermaid
graph TD
    Client[React / Mobile Client] -->|HTTPS| LB[Load Balancer]
    LB --> GW[API Gateway + Rate Limit Middleware]

    subgraph Rate Limiting Control & Data Plane
        GW -->|1. Lookup Rule - In-Memory Cache| Rules[Local Rule Cache]
        ConfigSvc[Config / Quota Service] -.->|Push / PubSub| Rules
        GW -->|2. Atomic EVALSHA Lua| Redis[(Redis Cluster)]
        GW -.->|Fallback on Redis Outage| Policy{Fail Policy<br/>Open vs Closed}
    end

    GW -->|Allowed| Service[Core Microservices]
    GW -->|429 + Retry-After| Client
    GW -.->|Async Metrics| Obs[Prometheus / Alerts]
```

**Why NOT hit the Rule DB on every request?**
Load quota rules into memory on each gateway pod and push updates via Config Service + Pub/Sub (or poll every 30s). Zero DB queries on the hot path!

---

## 5. Response Headers (HTTP 429)
- Standard headers returned on **every** response:
  - `X-RateLimit-Limit: 100`
  - `X-RateLimit-Remaining: 42`
  - `X-RateLimit-Reset: 1766500060`
- On rejection (**`HTTP 429 Too Many Requests`**):
  - `Retry-After: 4` (seconds until next token / window reset)
- *(Mention newer IETF draft headers `RateLimit-Limit`, `RateLimit-Remaining`, `RateLimit-Reset` as a bonus!)*

---

## 6. Deep Dives & Failure Modes (Senior Differentiators)

### 1. Eliminating Race Conditions (Why `GET` → compute → `SET` Fails!)
Under concurrent traffic across multiple gateway pods, two pods read `tokens = 1`, both allow the request, and both write `tokens = 0` (**lost update**).
- **Fix:** Execute the entire read-refill-check-decrement inside a **Redis Lua script** (loaded once via `EVALSHA`). Redis runs Lua scripts atomically on its single execution thread — zero race conditions, **one** network round trip!

### 2. Clock Skew Across Gateway Pods
- Pods with slightly drifted system clocks can disagree on window boundaries or compute negative elapsed time.
- **Fix:** Guard `elapsed = math.max(0, now - last_updated)` and prefer **`redis.call('TIME')`** inside Lua (or NTP-synced monotonic checks per shard).

### 3. Hot Keys & Redis Scaling
- A single global API key or viral tenant hitting 50K QPS will saturate one Redis shard.
- **Fixes:**
  - **Local L1 Batching:** Each gateway reserves a small batch (e.g., 10–50 tokens) locally and syncs periodically to Redis when traffic exceeds a threshold (trades slight over-admission for 10× fewer Redis ops!).
  - **Key Sharding:** Split hot key into `N` sub-keys (`key:{0..N-1}`) with `limit / N` per shard (route consistently by client IP or randomly).

### 4. Multi-Region Tradeoffs
- **Option A — Sticky Geo-Routing (Preferred default):** Route each user/API key to their nearest home region; rate-limit strictly inside local Redis (low latency, accurate).
- **Option B — Global Eventual Sync:** Async cross-region replication (CRDT counters / Kafka). Avoids cross-region RTT (100 ms+) on every request, tolerating brief overshoot during spikes.

### 5. Fail-Open vs Fail-Closed (Per Endpoint!)
- **Public read / catalog APIs:** `FAIL_OPEN` — never cause a full outage just because Redis rebooted.
- **Auth / OTP / Password Reset / Payment endpoints:** `FAIL_CLOSED` — fall back to strict local in-memory cap or reject (`503`) to prevent brute-force/cost attacks.

### 6. Client-Side / React UX on `429`
- Axios/fetch interceptor checks `status === 429`, reads **`Retry-After`**, applies **exponential backoff + jitter**, and caps max retries (prevents thundering herds from thousands of browser tabs retrying simultaneously!).

---

## 7. Observability & Tradeoffs
- **Metrics:** `rate_limit_allowed_total`, `rate_limit_blocked_total{endpoint,tier}`, `rate_limit_redis_latency_ms`, `rate_limit_degraded_total` (alert immediately if degraded > 0!).
- **Dry-run / Shadow Mode:** Deploy new quota rules in *shadow mode* first (log would-block without returning `429`) to prevent accidentally blocking legitimate paying customers!
