# 07. Distributed LRU Cache — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions

Design a high-throughput, low-latency **LRU Cache** system (both as an in-process library/L1 cache and a distributed L2 cache cluster like Redis/Memcached) that sits in front of a primary database.

### Clarifying Questions
1. **Read/Write Ratio & Workload:** Is this read-heavy (e.g., 95% reads / 5% writes, classic cache-aside) or write-heavy?  
   *Answer:* Read-heavy (95:5). Optimized for O(1) `GET` latency (<1ms local, <3ms network).
2. **Consistency Model:** Do we require strict linearizability between cache and DB, or is eventual consistency with TTL + explicit invalidation acceptable?  
   *Answer:* Eventual consistency with short TTLs + cache-aside invalidation (and versioned CAS where needed).
3. **Eviction & Expiration:** Should items expire via TTL as well as LRU eviction?  
   *Answer:* Yes — both capacity-based LRU eviction and per-key/default TTL expiration.
4. **Scale & Availability:** What is the target QPS, dataset size, and failure behavior?  
   *Answer:* 1M+ QPS cluster-wide, ~500 GB hot working set. On cache miss or node failure, fall back gracefully to origin DB without cascading collapse (stampede protection).

---

## 2. Back-of-the-Envelope Capacity Estimation

- **DAU:** 50M users, averaging 40 cacheable read requests/day -> **2B reads/day**.
- **Average Read QPS:** `2 * 10^9 / 86,400 ≈ 23,150 QPS` (at 10x peak + fanout multiplier of 4x internal service calls: **~925K–1M QPS**).
- **Write / Invalidation QPS (5%):** **~50K QPS** peak.
- **Working Set Storage (RAM):**
  - Assume 100M hot keys, average key + value + metadata overhead ≈ **2 KB** (e.g., JSON profile/product payload + 64B Redis/jemalloc dict/SDS overhead).
  - Total RAM: `100M * 2 KB = 200 GB`.
  - With 2x replication (1 primary + 1 replica per shard) and 25% headroom to avoid premature eviction: `200 GB * 2 * 1.25 = 500 GB` total cluster RAM.
  - Across **32 GB RAM** cache nodes: `500 / 32 ≈ 16` primary shards + 16 replicas = **32 nodes**.
- **Network Bandwidth:** `1M QPS * 2 KB ≈ 2 GB/s` (`16 Gbps`) aggregate egress across 16 shards (~1 Gbps per shard, well within 10/25 Gbps NICs).

---

## 3. Requirements

### Functional Requirements
- `get(key) -> value | None`: Return cached value if present and unexpired; promote to MRU.
- `put(key, value, ttl=None)`: Insert or update value with optional TTL; evict LRU entry if at capacity.
- `delete(key)`: Explicit invalidation on DB write.
- **Eviction & Metrics Hooks:** Emit metrics (`hits`, `misses`, `evictions`, `expired`) and optional callbacks.

### Non-Functional Requirements
- **Latency:** p99 < 1 ms (L1 in-process), p99 < 3 ms (L2 distributed Redis/Memcached).
- **Throughput:** 100K+ QPS per node; horizontal scaling via consistent hashing.
- **Thread Safety:** Lock-free or fine-grained sharded locking (`ShardedLRUCache`) to avoid single-lock contention on multi-core CPUs.
- **Resilience:** Protection against **Cache Stampede**, **Cache Penetration**, and **Cache Avalanche**.

---

## 4. High-Level Architecture

```mermaid
graph TD
    Client["Client / React App (TanStack Query)"] --> APIGW["API Gateway / Load Balancer"]
    APIGW --> App1["App Server 1 (L1 Sharded LRU + Singleflight)"]
    APIGW --> App2["App Server 2 (L1 Sharded LRU + Singleflight)"]

    App1 -->|"Consistent Hash Ring"| L2Shard1["L2 Cache Shard 1 (Primary + Replica)"]
    App1 -->|"Consistent Hash Ring"| L2Shard2["L2 Cache Shard 2 (Primary + Replica)"]
    App2 -->|"Consistent Hash Ring"| L2Shard1
    App2 -->|"Consistent Hash Ring"| L2Shard2

    App1 -->|"Cache Miss (Coalesced)"| DB["Primary Database (Postgres)"]
    App2 -->|"Cache Miss (Coalesced)"| DB

    DB -->|"CDC / Outbox"| InvalidationBus["Kafka / Redis PubSub"]
    InvalidationBus -->|"Invalidate L1 & L2"| App1
    InvalidationBus -->|"Invalidate L1 & L2"| App2
```

### End-to-End Read Flow (Cache-Aside + L1/L2 + Singleflight)
1. Request arrives at `App Server`.
2. **L1 Lookup:** Check local in-process `ShardedLRUCache` (e.g., 5s TTL for hot keys). Hit -> return in <100μs.
3. **Singleflight Coalescing:** On L1 miss, acquire per-key `Singleflight` slot so 1,000 concurrent requests for the same key result in **1** downstream L2/DB call.
4. **L2 Lookup:** Route via consistent hashing (with virtual nodes) to L2 Redis/Memcached shard. Hit -> backfill L1 and return.
5. **Origin Fallback:** On L2 miss, query Primary DB, populate L2 (`SET key val EX ttl_with_jitter`) and L1, release Singleflight waiters, and return.

---

## 5. API Design

### Internal Cache Proxy / REST Edge API
- **Read:** `GET /v1/cache/{namespace}/{key}`
  - Headers: `If-None-Match: "v42"` -> returns `304 Not Modified` if ETag matches.
  - Response `200 OK`:
    ```json
    {
      "key": "user:1042",
      "value": { "name": "Ada", "tier": "pro" },
      "version": 42,
      "ttl_remaining_ms": 284100
    }
    ```
    Response Headers: `ETag: "v42"`, `Cache-Control: private, max-age=60, stale-while-revalidate=30`.
- **Write (CAS / Conditional):** `PUT /v1/cache/{namespace}/{key}`
  - Headers: `If-Match: "v41"` (prevents stale overwrite during concurrent updates), `Idempotency-Key: <uuid>`.
  - Body: `{ "value": { ... }, "ttl_seconds": 300 }`
- **Invalidate:** `DELETE /v1/cache/{namespace}/{key}` -> returns `204 No Content`.

---

## 6. Database Schema & Memory Layout

### Redis L2 Key Layout & Eviction Config
- Key format: `{namespace}:v{schema_ver}:{entity_id}` (e.g., `usr:v2:1042`) — hash tags `{1042}` ensure co-location on the same Redis Cluster slot when needed.
- Config: `maxmemory 24gb`, `maxmemory-policy allkeys-lru` (approximated LRU sampling `maxmemory-samples 10`, or `allkeys-lfu` for skewed workloads).

### Backing Store (PostgreSQL) — Versioned Entities for Stale-Write Prevention
```sql
CREATE TABLE cached_entities (
    entity_type   VARCHAR(32) NOT NULL,
    entity_id     VARCHAR(64) NOT NULL,
    payload       JSONB       NOT NULL,
    version       BIGINT      NOT NULL DEFAULT 1,
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (entity_type, entity_id)
);

CREATE INDEX idx_cached_entities_updated ON cached_entities (updated_at DESC);
```
- **Why `version`?** Using `SET key val` only if incoming `version > cached_version` (via Redis Lua script) eliminates the classic race where a slow read overwrites a newer write.

---

## 7. Deep Dives & Failure Modes

### 1. Cache Stampede (Thundering Herd)
- **Failure Mode:** A viral key expires at `T=0`. 10,000 concurrent requests miss L2 simultaneously and hammer Postgres, exhausting DB connections.
- **Mitigations:**
  - **Singleflight / Request Coalescing:** Per-key mutex/future in the app tier (`CacheAsideService` in `src/service.py`) ensures only 1 goroutine/thread queries DB; the other 9,999 await the same result.
  - **Probabilistic Early Expiration (XFetch):** Recompute before TTL expires with probability proportional to recompute cost (`now - delta * beta * ln(rand()) >= expiry`), refreshing the cache asynchronously before hard expiry.

### 2. Cache Penetration (Non-Existent Keys)
- **Failure Mode:** Malicious traffic or bugs query random non-existent IDs (`user:-99999`). Every request misses cache and hits DB.
- **Mitigations:**
  - **Bloom Filter** in front of L2: Rejects keys definitely not in DB in O(k) bit checks (~1.2 bytes/key for 1% false positive rate).
  - **Null-Object Caching:** Cache a sentinel `NULL` marker with a short TTL (e.g., 30–60s) so repeated misses for the same bad key are absorbed by cache.

### 3. Cache Avalanche (Mass Simultaneous Expiry / Shard Down)
- **Failure Mode:** A bulk job loads 1M keys with `TTL = 3600s`. All 1M expire at the exact same second, or a cache shard restarts cold.
- **Mitigations:**
  - **Jittered TTLs:** `ttl = base_ttl + random.uniform(0, 0.2 * base_ttl)` spreads expirations smoothly.
  - **Circuit Breaker + Stale-While-Error:** If DB latency spikes, serve slightly stale cached data (soft TTL vs hard TTL) instead of failing.

### 4. Hot Keys & Consistent Hashing
- **Failure Mode:** One celebrity profile gets 200K QPS, saturating a single L2 Redis shard's single-threaded event loop.
- **Mitigations:**
  - **L1 In-Process Cache:** Each app server caches top-K hot keys locally for 1–5s (`ShardedLRUCache`), absorbing 99% of hot-key traffic before it ever hits L2.
  - **Consistent Hashing with Virtual Nodes:** 150–200 vnodes per physical shard ensures uniform key distribution and minimal key movement (`1/N`) when scaling shards.
  - **Key Salting (Read Replicas):** Append `#0..#k` to ultra-hot keys across shards if L1 isn't enough.

### 5. React Frontend Caching & Optimistic UI Angle
- **Client-Side LRU / SWR:** Use **TanStack Query** (`staleTime`, `gcTime`) or **SWR** so the browser itself acts as an L0 cache with LRU garbage collection.
- **Optimistic Updates:** On mutation (`useMutation`), snapshot previous cache, optimistically update the query cache, and roll back via `onError` if the server rejects; call `queryClient.invalidateQueries` in `onSettled`.
- **Conditional Requests:** Send `If-None-Match` (`ETag`) so `304 Not Modified` avoids re-serializing/transferring large JSON payloads.

---

## 8. Observability & Tradeoffs

### Key Metrics & Alerts
- **Cache Hit Ratio:** `hits / (hits + misses)` — alert if `< 85%` (indicates undersized cache, key explosion, or broken key normalization).
- **Eviction Rate & Expired Ratio:** Spike in capacity evictions indicates memory pressure; spike in expired indicates TTL too short.
- **Singleflight Coalescing Ratio:** `coalesced_waiters / total_misses` — measures stampede protection effectiveness.
- **p99 Latency:** L1 `< 0.5ms`, L2 `< 3ms`, DB fallback `< 50ms`.

### Eviction Policy Tradeoffs
| Policy | Hit Ratio | Overhead | Scan Resistance | Best Use Case |
| :--- | :--- | :--- | :--- | :--- |
| **LRU (HashMap + DLL)** | High for recency | O(1), 2 pointers/node | Poor (1-hit wonders evict hot items) | General-purpose L1/L2 caches |
| **LFU** | Highest for skewed Zipfian | O(1) w/ frequency buckets | Good, but slow to adapt to shifting trends | Static hot-key catalogs |
| **W-TinyLFU (Caffeine)** | Best overall | Sketch + Segmented LRU | Excellent | High-throughput JVM/in-memory caches |
| **Clock / Second-Chance** | Slightly lower than LRU | 1 bit/entry, no pointer churn | Moderate | OS page caches, low-memory embedded |
