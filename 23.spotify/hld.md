# Spotify — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design a music streaming platform supporting 100M+ tracks, search, playlists, low-latency audio streaming, and cross-device playback sync.

## 2. Capacity Estimation
- **200M DAU**, avg 1 hour audio/day (~128 kbps = ~57 MB/user/day) → **~11 PB/day CDN egress** (served 99%+ from CDN edge caches, never origin!).
- **Audio catalog:** `100M songs × 4 bitrates × ~4 MB avg ≈ 1.6 PB` in S3/GCS.

## 3. High-Level Architecture
```mermaid
graph TD
    Client[React Web / Mobile Player] -->|Range Requests / HLS Audio| CDN[Edge CDN]
    CDN -.->|Cache Miss| S3[(S3 Audio Chunks)]
    Client -->|REST + WSS| GW[API Gateway]
    GW --> CatalogSvc[Catalog & Playlist Service]
    CatalogSvc --> DB[(Postgres / Cassandra)]
    CatalogSvc --> Redis[(Redis - Playback State)]
    Client -.->|Play Events| Kafka[Kafka -> Royalty & Recs Pipeline]
```

## 4. Deep Dives & Failure Modes
1. **Sub-200ms Playback Start:** Pre-fetch the first 5–10s audio chunk of the next queued track; stream via HTTP Range requests / HLS from nearest CDN PoP.
2. **Royalty & Play-Count Pipeline:** Emit `TrackPlayed30s` events to Kafka (deduplicated per session) so royalty accounting is durable and never blocks audio playback.
3. **React Web Audio UX:** Web Audio API / `<audio>` preloading, optimistic playlist reordering, and WebSocket sync for "Spotify Connect" device handoff.
