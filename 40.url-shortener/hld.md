# URL Shortener — High-Level Design (HLD)

## 1. Problem Statement & Capacity Estimation
Assume **100M new URLs/month** (~40 writes/sec), **100:1 read:write** → **10B redirects/month** (~4,000 avg / ~20,000 peak QPS).
- **7-char Base62 space:** `62^7 ≈ 3.5 trillion` unique codes!
- **5-year storage:** `6B URLs × 500 B ≈ 3 TB` (sharded Postgres/DynamoDB + Redis hot 20% cache ≈ 600 GB RAM).

## 2. High-Level Architecture
```mermaid
graph TD
    Client[Browser] -->|GET /abc123| CDN[CDN / API Gateway]
    CDN --> RedirectSvc[Redirect Service]
    RedirectSvc -->|Cache-Aside| Redis[(Redis Cluster)]
    RedirectSvc -->|Miss| DB[(Sharded DB - hash code)]
    RedirectSvc -.->|Async Click Event| Kafka[Kafka -> ClickHouse Analytics]
```

## 3. Deep Dives & Failure Modes
1. **301 vs 302 Redirect:**
   - `301 Moved Permanently`: Browser caches redirect (lowers server load, **breaks click analytics**).
   - `302 Found`: Browser hits shortener every time (**enables real-time analytics & link editing**).
2. **Zero-Collision Key Generation:** Pre-allocate counter ranges per pod from ZooKeeper/Postgres sequence (`block = 10,000 IDs`) + Base62 encode (or shuffle bits with Feistel/XOR so URLs aren't trivially enumerable).
3. **Cache Penetration Protection:** Bloom filter or short-TTL negative cache for unknown short codes.
