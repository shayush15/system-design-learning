# Stack Overflow — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design a developer Q&A platform supporting questions, answers, comments, tags, up/down voting, accepted answers, user reputation, and full-text/tag search.

**Clarifying questions:**
- Read:Write ratio? → **~100:1** (millions of developers reading answers vs posting/voting).
- Vote invariants? → One vote per `(user_id, target_id)` (toggle/flip allowed, never double-count).
- Search requirements? → Search by keyword + tag filter, sorted by votes or recency.

---

## 2. Back-of-the-Envelope Capacity Estimation
Assume **20M DAU**, **100M reads/day**, **1M writes (questions/answers/votes)/day**:
- **Read QPS:** `100M / 86,400 ≈ 1,150 avg / 5,000 peak QPS`.
- **Write QPS:** `1M / 86,400 ≈ 12 avg / 100 peak QPS`.
- **Storage/year:** ~50M posts × 2 KB ≈ 100 GB/year (easily fits in Postgres + read replicas + Redis cache).

---

## 3. Requirements
- **Functional:** Post/search questions by tags & keywords, post answers/comments, vote once per post, accept one answer per question, award reputation & badges.
- **Non-Functional:** Low read latency (< 50 ms via CDN/Redis), strong consistency on vote uniqueness, eventual consistency for reputation/search.

---

## 4. High-Level Architecture

```mermaid
graph TD
    Client[React Web Client] -->|GET Question| CDN[CDN / Edge Cache]
    Client -->|POST Vote / Answer| GW[API Gateway]
    GW --> Svc[Q&A Service]
    Svc -->|ACID + Outbox| DB[(PostgreSQL Primary)]
    DB -.-> RO[(Read Replicas)]
    Svc -->|Hot Questions Cache| Redis[(Redis Cluster)]
    Outbox[Outbox Relay] --> DB
    Outbox -->|VoteCast / Accepted| Kafka[Kafka]
    Kafka --> RepWorker[Reputation & Badge Worker]
    Kafka --> SearchIdx[Search Indexer -> OpenSearch]
```

---

## 5. API Design & Schema
- `POST /api/v1/questions` — `{title, body, tags[]}`
- `POST /api/v1/posts/{post_id}/vote` — `{vote_type: "UP" | "DOWN"}` (idempotent toggle)
- `POST /api/v1/questions/{q_id}/accept/{a_id}` — Author-only acceptance
- **Schema:**
  - `posts (id PK, parent_id NULL, author_id, post_type, title, body, vote_count INT, accepted_answer_id NULL)`
  - `votes (user_id, post_id, vote_type, PRIMARY KEY(user_id, post_id))` — DB-level uniqueness!
  - `tags` + `post_tags (post_id, tag_id)` with composite index `(tag_id, vote_count DESC)`.

---

## 6. Deep Dives & Failure Modes
1. **Atomic Vote Deduplication:** Insert/upsert into `votes (user_id, post_id)` and compute `delta` (`+1`, `-1`, or `+2` on flip) in the same Postgres transaction. Never trust client-sent `vote_count`.
2. **Hot Question Caching + Stampede Protection:** Popular questions cached in Redis (`TTL 5 min + jitter`) with single-flight on cache miss; CDN caches anonymous reads.
3. **React Frontend UX:** Optimistic upvote button increments count immediately via TanStack Query `onMutate`; rolls back cleanly if server returns `403` (self-vote) or `409`.

---

## 7. Observability & Tradeoffs

| Decision | Chosen | Alternative | Why |
| :--- | :--- | :--- | :--- |
| Vote Uniqueness | Composite PK `(user_id, post_id)` | Redis Set only | Durable source of truth |
| Search | Postgres GIN → OpenSearch | `LIKE '%q%'` | Full-text + tag ranking at scale |
| Reputation | Async Outbox Worker | Sync inside vote TX | Keeps vote latency low & decoupled |
