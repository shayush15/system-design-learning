# LinkedIn — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design a professional network supporting profiles, bidirectional connections, mutual connection / "People You May Know" recommendations, job postings & applications, and posts.

## 2. Capacity Estimation
- **1B total members, 150M DAU**, avg ~500 connections/member (~75B edges).
- **Graph reads (profile + mutuals):** ~30K peak QPS → store adjacency lists in a distributed **Graph Cache / Neo4j / Economic KV store** + Postgres primary.

## 3. High-Level Architecture
```mermaid
graph TD
    Client[React Web Client] --> GW[API Gateway]
    GW --> ProfileSvc[Profile & Graph Service]
    GW --> JobSvc[Jobs & Applications Service]
    ProfileSvc --> DB[(PostgreSQL)]
    ProfileSvc --> GraphCache[(Redis Graph / Adjacency Cache)]
    JobSvc --> Search[(Elasticsearch - Jobs)]
    JobSvc -.-> Outbox[Outbox -> Kafka -> Recruiter Alerts]
```

## 4. Deep Dives & Failure Modes
1. **2nd-Degree Mutual Connections:** Compute intersection of sorted adjacency sets (`SINTER` in Redis or bidirectional BFS) with pre-computed friend-of-friend candidate caches refreshed asynchronously.
2. **Idempotent Connection Requests:** Enforce canonical pair key `(min(u1, u2), max(u1, u2))` with `UNIQUE` constraint so simultaneous requests from both sides collapse cleanly.
3. **Job Applications:** Enforce `UNIQUE(job_id, applicant_id)` so double-clicks never submit duplicate applications.
