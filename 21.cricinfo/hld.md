# Cricinfo — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design a live cricket scoring & commentary platform handling massive traffic spikes (50M+ concurrent viewers during major matches).

## 2. Back-of-the-Envelope Capacity Estimation
- **50M concurrent viewers** polling/streaming every 5s → **10M edge QPS** (must be absorbed by **CDN / Edge SSE**, NOT origin Postgres!).
- **Origin writes:** 1 ball every ~30s per live match (~100 live matches → < 5 writes/sec).

## 3. High-Level Architecture
```mermaid
graph TD
    Scorer[Match Scorer Console] -->|POST /ball - Idempotent| API[Ingestion API]
    API -->|Write Ball + Scorecard| DB[(PostgreSQL)]
    API -->|Publish BallEvent| PubSub[Kafka / Redis PubSub]
    PubSub --> Edge[Edge SSE / CDN Push Workers]
    Edge -->|SSE / Cached JSON| Viewers[50M React / Mobile Viewers]
```

## 4. Deep Dives & Failure Modes
1. **Absorbing 50M Concurrent Viewers:** Push ball updates to CDN/edge cache (1–2s micro-caching + SSE fan-out) so origin DB sees constant O(1) traffic regardless of viewer count.
2. **Idempotent Ball Sequence:** Key each delivery by `(match_id, innings, over, ball_seq)` so scorer retries never double-count runs.
3. **React Frontend UX:** Use `EventSource` (SSE) with automatic `Last-Event-ID` reconnect and commentary list virtualization.
