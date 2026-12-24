# High-Level Design: Distributed NxN Tic-Tac-Toe Platform

## 1. Problem Statement & Clarifying Questions

Design a scalable online Tic-Tac-Toe service supporting 1v1 matchmaking, human-vs-AI games, customizable NxN boards, real-time move synchronization, undo/replay, and match history.

| # | Clarifying Question | Assumed Answer |
|---|---|---|
| 1 | Are boards strictly 3x3 or configurable NxN? | Configurable `N` (3 <= N <= 10), win condition = `N` in a row/col/diagonal. |
| 2 | Do we need real-time push updates or polling? | Real-time via WebSockets (with REST fallback + `ETag`/`version` for optimistic concurrency). |
| 3 | Should games support undo and full match replay? | Yes. Friendly/AI games allow undo; all completed games store an immutable move log for replay. |
| 4 | What is the consistency model for moves? | Strong consistency per `game_id` (serialized per match via Redis Lua / Postgres row lock or single-writer shard). |
| 5 | What scale should we target? | 5M DAU, 500K concurrent active matches at peak. |

---

## 2. Back-of-the-Envelope Capacity Estimation

- **DAU**: 5,000,000 users; average 4 games/user/day -> **20M games/day**.
- **Average moves per game**: ~7 moves -> **140M moves/day**.
- **Average Write QPS (moves)**: `140M / 86,400` ≈ **1,620 QPS**.
- **Peak Write QPS (3x peak)**: ~**4,860 moves/sec** (plus ~1,000 game creations/sec).
- **Peak Read/State Sync QPS**: ~**15,000 QPS** (mostly served over persistent WebSocket connections).
- **Storage per Game**:
  - Match metadata: ~200 bytes
  - Move log (avg 7 moves * ~40 bytes): ~280 bytes -> **~500 bytes/game**
  - Daily storage: `20M * 500 B` = **10 GB/day** -> **~3.65 TB/year** (easily fits in partitioned PostgreSQL + cold S3 archival after 90 days).
- **Redis Active Match RAM**:
  - 500K concurrent games * ~1 KB (board state + counters + metadata) ≈ **500 MB RAM** (comfortably fits on a single Redis shard, though we shard by `game_id` for throughput and HA).

---

## 3. Requirements

### Functional Requirements
1. Create a game (`N`, human vs human or human vs AI difficulty).
2. Join / matchmake into an open game.
3. Submit a move `(row, col)` with idempotency and turn validation.
4. O(1) win and draw detection on every move.
5. Undo last move (for casual/AI mode) and fetch full replay timeline.
6. Real-time move broadcast to opponent and spectators.

### Non-Functional Requirements
- **Low Latency**: `< 50 ms` p99 move acknowledgement.
- **Strict Correctness**: Zero double-moves on the same cell or out-of-turn state corruption under concurrent retries.
- **High Availability**: 99.95% uptime; stateless API/WS gateways with Redis-backed active game state.
- **Observability**: Per-shard lock contention, WS fanout lag, and move validation error metrics.

---

## 4. High-Level Architecture

```mermaid
graph TD
    Client["Web / Mobile React Client"] -->|REST + Idempotency-Key| LB["API Gateway / Load Balancer"]
    Client <-->|WebSocket / WSS| WS["WS Gateway Fleet"]
    LB --> GameSvc["Game Service (Stateless)"]
    WS --> GameSvc
    GameSvc -->|Atomic Lua / State| Redis["Redis Cluster (Active Games)"]
    GameSvc -->|Async / Outbox| Kafka["Kafka (Match Events)"]
    GameSvc -->|Durable Write| PG["PostgreSQL (Matches & Moves)"]
    Kafka --> ReplaySvc["Replay & Analytics Consumer"]
    Kafka --> WS
    GameSvc --> AIEngine["AI Worker (Minimax / Heuristic)"]
```

### End-to-End Move Flow
1. Client sends `POST /v1/games/{game_id}/moves` (or WS `make_move` frame) with `Idempotency-Key` and `If-Match: "v3"`.
2. `Game Service` routes to the Redis shard owning `game_id` and executes an atomic Lua script (or acquires a short-lived `RLock` / Postgres `SELECT ... FOR UPDATE`) verifying: game is `IN_PROGRESS`, `version == 3`, `player == current_turn`, and `cell` is empty.
3. `Board` updates cell and increments O(1) `row[r]`, `col[c]`, `diag`, `anti_diag` counters. If `abs(counter) == N`, status becomes `WON`; if `move_count == N*N`, `DRAW`.
4. State + Outbox event are persisted; WS Gateway pushes the `MoveApplied` event to the opponent.

---

## 5. API Design

### Create Game
`POST /v1/games`
```json
{
  "board_size": 3,
  "mode": "PVP | AI_MINIMAX",
  "creator_symbol": "X"
}
```
Response `201 Created`: `{ "game_id": "g_987", "version": 0, "status": "IN_PROGRESS" }`

### Make Move (Idempotent + Optimistic Locking)
`POST /v1/games/{game_id}/moves`
Headers:
- `Idempotency-Key: uuid-v4`
- `If-Match: "3"`

Body: `{ "row": 1, "col": 1 }`
Response `200 OK`:
```json
{
  "game_id": "g_987",
  "version": 4,
  "status": "IN_PROGRESS",
  "next_turn": "O",
  "winner": null,
  "move": { "seq": 4, "player_id": "u_1", "symbol": "X", "row": 1, "col": 1 }
}
```
Error codes: `409 Conflict` (stale `If-Match` version or cell occupied), `403 Forbidden` (not your turn), `422 Unprocessable Entity` (out of bounds).

### List / Replay Moves (Cursor Pagination)
`GET /v1/games/{game_id}/moves?cursor=0&limit=50`

### WebSocket Protocol
- Client -> Server: `{ "type": "MOVE", "game_id": "g_987", "row": 1, "col": 1, "client_seq": 4 }`
- Server -> Client: `{ "type": "STATE_UPDATE", "version": 4, "board_delta": ..., "status": "WON", "winner": "X" }`

---

## 6. Database Schema & Indexes

### PostgreSQL (Durable Storage)
```sql
CREATE TABLE games (
    game_id       UUID PRIMARY KEY,
    board_size    SMALLINT NOT NULL CHECK (board_size BETWEEN 3 AND 10),
    player_x_id   UUID NOT NULL,
    player_o_id   UUID, -- NULL for AI
    status        VARCHAR(16) NOT NULL, -- IN_PROGRESS, WON, DRAW
    winner_symbol CHAR(1),
    version       INT NOT NULL DEFAULT 0,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_games_player_x_created ON games (player_x_id, created_at DESC);
CREATE INDEX idx_games_active_status ON games (status) WHERE status = 'IN_PROGRESS';

CREATE TABLE game_moves (
    game_id       UUID NOT NULL REFERENCES games(game_id),
    seq_num       INT NOT NULL,
    player_id     UUID,
    symbol        CHAR(1) NOT NULL,
    row_idx       SMALLINT NOT NULL,
    col_idx       SMALLINT NOT NULL,
    is_undone     BOOLEAN NOT NULL DEFAULT FALSE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (game_id, seq_num)
);
```

### Redis (Active Match Hot State)
- Key: `game:{game_id}` (Hash/JSON) with `TTL = 24h`:
  - `board`: flattened string `"X..O....."`
  - `rows`, `cols`, `diag`, `anti_diag`: integer arrays/values for O(1) win check
  - `version`, `turn`, `move_count`, `status`
- Key: `idem:{game_id}:{idempotency_key}` -> cached response (`TTL = 10m`).

---

## 7. Deep Dives & Failure Modes

### 1. Concurrency & Race Conditions (Double-Click / Simultaneous Moves)
- **Problem**: A player double-taps a cell, or two threads submit moves concurrently.
- **Solution**: Combine `Idempotency-Key` (deduplicates network retries) with `If-Match` version check inside an atomic Redis Lua script (or Postgres `UPDATE games SET version = version + 1 WHERE game_id = $1 AND version = $2`). Stale requests fail fast with `409 Conflict`.

### 2. Dual-Write Problem (State Update vs. WebSocket Notification)
- **Problem**: Updating Redis/Postgres succeeds, but publishing to Kafka/WS fails, leaving the opponent's UI frozen.
- **Solution**: Use the **Transactional Outbox** pattern in Postgres (or Redis Streams `XADD` inside the same Lua script) so state mutation and event emission are atomic. A relay worker publishes to Kafka/WS with at-least-once delivery; clients deduplicate by `version`.

### 3. React Frontend Architecture & Optimistic UI
- **Optimistic Updates**: When the user clicks cell `(r, c)`, React immediately renders the mark locally with a pending indicator and increments a local `pendingVersion`.
- **Reconciliation**: On `200 OK` or WS `STATE_UPDATE`, if `server.version === local.version`, confirm the mark. On `409 Conflict` or network timeout, roll back to the last authoritative server snapshot.
- **Reconnect Sync**: On WS reconnect, the client sends `last_seen_version` and fetches missed moves via `GET /moves?cursor={last_seen_version}`.

### 4. AI Computation Offloading
- For `N = 3`, Minimax has at most `9!` states (trivial < 1 ms). For `N >= 4`, full Minimax explodes (`16!` states), so the AI Worker uses **depth-limited Alpha-Beta pruning + heuristic line evaluation** with a strict `50 ms` time budget.

---

## 8. Observability & Tradeoffs

### Key Metrics & Alerts
- `ttt_move_latency_ms` (p50, p95, p99) — Alert if p99 > 80 ms.
- `ttt_optimistic_lock_conflicts_total` — Spike indicates client retry storm or UI bug.
- `ttt_ws_broadcast_lag_ms` — Alert if > 150 ms.

### Architecture Tradeoffs
| Decision | Option Chosen | Alternative | Tradeoff |
|---|---|---|---|
| Active State Store | Redis Cluster (Lua) | PostgreSQL Row Locks | Redis gives sub-ms latency & 100k+ QPS; requires async/outbox sync to PG for durability. |
| Real-time Transport | WebSockets | Server-Sent Events (SSE) | WS supports bidirectional low-latency moves; SSE is simpler over HTTP/2 but requires REST POST for moves. |
| Win Detection | O(1) Row/Col/Diag Counters | O(N^2) Board Scan | Counters add O(N) memory per board and must be decremented on `undo()`, but keep move validation O(1). |
