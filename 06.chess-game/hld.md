# Chess Game — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design an online real-time Chess platform (Chess.com / Lichess style) supporting matchmaking, live 1v1 games, authoritative move validation, blitz/rapid clocks, spectator mode, and game replay.

**Clarifying questions:**
- Authoritative move validation on server? → **Yes** (never trust client moves; prevents illegal moves & clock tampering).
- Real-time latency target? → **< 100 ms** p95 move broadcast.
- Game modes & clocks? → Blitz (3+2), Rapid (10+0), Classical; server-authoritative clock sync.
- Persistence? → Hot active games in **Redis**; completed PGN/move history archived in **PostgreSQL**.

---

## 2. Back-of-the-Envelope Capacity Estimation
Assume **5M DAU**, **10M games/day**, avg **40 moves/game** (80 plies):
- **Moves/day:** `10M × 80 = 800M moves/day` → `~9,250 avg QPS` | **Peak (4×):** `~37,000 moves/sec`.
- **Concurrent active games (avg 10 min):** `~70K–150K` active games → `150K × ~2 KB` (FEN + move list + clocks) ≈ **~300 MB Redis RAM**.
- **Storage/year:** `10M games/day × 365 × 1 KB (compressed PGN) ≈ 3.65 TB/year`.

---

## 3. Requirements

### Functional Requirements
- Matchmaking by Elo rating + time control.
- Authoritative move validation (legal piece paths, check, checkmate, stalemate, castling, promotion, resignation/draw).
- Server-tracked clocks with increment and timeout detection.
- Spectator broadcast & post-game PGN replay.

### Non-Functional Requirements
- **Low Latency:** < 100 ms move round-trip via persistent WebSockets.
- **Sticky/Partitioned Match State:** Single-writer authority per `game_id` to prevent split-brain moves.
- **High Availability:** Stateless WebSocket gateways + Redis Cluster + async Postgres archival.

---

## 4. High-Level Architecture

```mermaid
graph TD
    P1[White Player - React] <-->|WSS| WSGW[WebSocket Gateway]
    P2[Black Player - React] <-->|WSS| WSGW
    Spec[Spectators] <-->|WSS / SSE| WSGW

    WSGW -->|Route by game_id| MatchSvc[Game Engine Cluster - Consistent Hash]
    MatchSvc -->|Read/Write Active FEN + Clocks| Redis[(Redis Cluster)]
    MatchSvc -->|Publish Move Event| PubSub[Redis Pub/Sub or Kafka]
    PubSub --> WSGW
    MatchSvc -.->|On Game Over| DB[(PostgreSQL - Games & PGN)]
```

### Move Flow
1. White sends `{game_id, from: "e2", to: "e4", client_seq: 1}` over WebSocket.
2. Gateway routes to the `Game Engine` pod owning `game_id` (consistent hashing / Redis distributed lock).
3. Engine validates turn, piece legality, king safety, updates server clock, writes new FEN + move to Redis, and publishes `MovePlayed` to opponent + spectators.
4. On checkmate/stalemate/timeout, engine persists final PGN to Postgres and triggers Elo rating update asynchronously.

---

## 5. API Design

- **WebSocket Client → Server:** `{"type": "MOVE", "game_id": "g_123", "from": "e2", "to": "e4", "promotion": "Q", "ply": 1}`
- **WebSocket Server → Clients:** `{"type": "MOVE_APPLIED", "ply": 1, "fen": "...", "white_ms": 179400, "black_ms": 180000, "status": "ACTIVE"}`
- **REST Replay:** `GET /api/v1/games/{game_id}` → returns PGN, moves, players, and final result.

---

## 6. Database Schema & Indexes (PostgreSQL)

### `games`
| Column | Type | Constraints / Indexes |
| :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` |
| `white_id` | `VARCHAR(36)` | `NOT NULL` |
| `black_id` | `VARCHAR(36)` | `NOT NULL` |
| `result` | `VARCHAR(20)` | `WHITE_WIN`, `BLACK_WIN`, `DRAW` |
| `pgn` | `TEXT` | `NOT NULL` |
| `ended_at` | `TIMESTAMPTZ` | `NOT NULL` |

- **Indexes:** `(white_id, ended_at DESC)` and `(black_id, ended_at DESC)` for fast player match history.

---

## 7. Deep Dives & Failure Modes

1. **Authoritative Clock & Lag Compensation:** Server records `turn_started_at` on each move; deducts `now - turn_started_at` (capped with small network grace window e.g. 150 ms) so clients cannot freeze clocks.
2. **Idempotent Move Sequence (`ply`):** Reject duplicate or out-of-order `ply` numbers on reconnect so network retries never double-move.
3. **Spectator Fan-out Isolation:** Popular grandmaster games (100K spectators) fan out via Pub/Sub → edge WebSocket pods; players' move channel stays isolated from spectator backpressure.
4. **React Frontend UX:** Render optimistic piece drag locally, highlight legal squares using cached client-side move map, play sound/animation on `MOVE_APPLIED`, and snap back cleanly if server sends `ILLEGAL_MOVE`.

---

## 8. Observability & Tradeoffs

| Decision | Chosen | Alternative | Why |
| :--- | :--- | :--- | :--- |
| Transport | WebSockets | HTTP Polling | Sub-100ms bidirectional move & clock sync |
| Active State | Redis + Consistent Hash | Postgres per move | 37K moves/sec needs in-memory speed |
| Move Authority | Server-side | Client-side | Prevents cheating & clock manipulation |
