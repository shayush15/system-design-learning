# Social Network — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design a social network supporting user profiles, friend/follow relationships, posts (text/media), likes, comments, and a ranked chronological News Feed.

**Clarifying questions:**
- Scale? → **100M DAU**, 50M posts/day, 1B feed reads/day (20:1 read:write).
- Celebrity fan-out? → Hybrid model (push for normal users, pull/merge for accounts > 10K followers).
- Consistency? → **AP / Eventual consistency** for feed delivery (< 5s propagation); strong consistency for friend requests & privacy blocks.

---

## 2. Back-of-the-Envelope Capacity Estimation
- **Feed Read QPS:** `1B / 86,400 ≈ 11,500 avg / 50,000 peak QPS`.
- **Post Write QPS:** `50M / 86,400 ≈ 580 avg / 2,500 peak QPS`.
- **Redis Feed Timeline RAM:** `100M users × 200 post_ids × 8 B ≈ 160 GB` (sharded across Redis Cluster).

---

## 3. High-Level Architecture

```mermaid
graph TD
    Client[React Web / Mobile] -->|GET /feed?cursor=...| GW[API Gateway]
    GW --> FeedSvc[Feed Service]
    GW --> PostSvc[Post & Graph Service]
    PostSvc -->|Write Post + Outbox| DB[(Postgres / Sharded DB)]
    Outbox --> Kafka[Kafka]
    Kafka --> Fanout[Fan-out Workers]
    Fanout -->|Push post_id to non-celebrity followers| Redis[(Redis Sorted Sets - Timelines)]
    FeedSvc -->|Read ZREVRANGE + Merge Celebrities| Redis
    FeedSvc -->|Hydrate Post Bodies| PostCache[(Redis Post Cache)]
```

---

## 4. Deep Dives & Failure Modes
1. **Hybrid Fan-out (The #1 Bonus Answer):**
   - **Push (Fan-out on Write)** for normal users (< 10K followers): O(1) feed read from Redis `ZREVRANGE`.
   - **Pull (Fan-out on Read)** for celebrities (10M+ followers): avoids 10M Redis writes per tweet; `FeedService` merges the user's pre-computed timeline with recent posts from followed celebrities at read time.
2. **Privacy & Block Enforcement:** Filter blocked/private posts at hydration time (`can_view(viewer, post)`) so stale timeline IDs never leak deleted or blocked content.
3. **React Frontend UX:** Cursor-based infinite scroll (`useInfiniteQuery`), optimistic Like button, and virtualized feed cards.

---

## 5. Observability & Tradeoffs

| Decision | Chosen | Alternative | Why |
| :--- | :--- | :--- | :--- |
| Feed Fan-out | Hybrid Push + Pull | Pure Push | Prevents celebrity write amplification |
| Timeline Store | Redis `ZSET` (IDs only) | Full post JSON in every inbox | Saves 20× RAM & updates edits/deletes cleanly |
| Pagination | Cursor (`created_at, post_id`) | `OFFSET` | No duplicate/skipped posts on live inserts |
