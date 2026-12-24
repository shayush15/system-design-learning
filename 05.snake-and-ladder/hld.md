# High-Level Design: Online Multiplayer Snake & Ladder Platform

## 1. Problem Statement & Clarifying Questions

Design a scalable multiplayer Snake & Ladder service supporting custom board configurations, 2-6 players per room, server-authoritative dice rolls, real-time turn broadcasts, and match audit logs.

| # | Clarifying Question | Assumed Answer |
|---|---|---|
| 1 | Who generates the dice roll (client or server)? | Strictly **server-authoritative** (CSPRNG) to prevent client-side cheating. |
| 2 | Are boards fixed 10x10 (100 cells) or customizable? | Customizable `N` (e.g., 50-200) with custom Snake/Ladder placements validated to be cycle-free. |
| 3 | What happens on overshooting the final square? | Configurable per room: `EXACT_ROLL` (stay in place) or `BOUNCE_BACK` (rebound from final square). |
| 4 | How many players and concurrent rooms? | 2-6 players/room; 2M DAU, 200K concurrent active rooms at peak. |
| 5 | Do we need reconnect & AFK handling? | Yes. Turn timers (e.g., 15s) auto-roll or skip AFK players; clients sync via `version` on reconnect. |

---

## 2. Back-of-the-Envelope Capacity Estimation

- **DAU**: 2,000,000 users; average 3 games/user/day, avg 4 players/game -> **1.5M games/day**.
- **Average turns per game**: ~60 dice rolls -> **90M turn events/day**.
- **Average Write QPS**: `90M / 86,400` ≈ **1,040 rolls/sec**.
- **Peak Write QPS (3x peak)**: ~**3,120 rolls/sec**.
- **Peak Fanout QPS**: Avg 4 players/room -> `3,120 * 4` ≈ **12,480 WS messages/sec**.
- **Storage per Game**:
  - Match + board config: ~1 KB
  - 60 turn events * ~50 B: ~3 KB -> **~4 KB/game**
  - Daily storage: `1.5M * 4 KB` = **6 GB/day** -> **~2.2 TB/year**.
- **Redis Active Room RAM**:
  - 200K active rooms * ~2 KB (board jump map + player positions + turn queue) ≈ **400 MB RAM**.

---

## 3. Requirements

### Functional Requirements
1. Create a room with custom board size, validated Snake/Ladder jumps, dice count, and overshoot rule.
2. Join room (2-6 players) and start match.
3. Server-side dice roll, position calculation, jump resolution, and win detection.
4. Real-time turn broadcast to all players in the room.
5. Turn timeout / AFK auto-roll and full match event log.

### Non-Functional Requirements
- **Fairness & Integrity**: Server-side CSPRNG dice; cycle-free board validation at room creation.
- **Low Latency**: `< 60 ms` p99 roll-to-broadcast latency.
- **Fault Tolerance**: Stateless gateways; room state survives gateway restarts via Redis + PostgreSQL.

---

## 4. High-Level Architecture

```mermaid
graph TD
    Client["React Web / Mobile Client"] -->|REST Room API| LB["API Gateway"]
    Client <-->|WSS Turn Stream| WS["WebSocket Gateway"]
    LB --> RoomSvc["Room & Match Service"]
    WS --> RoomSvc
    RoomSvc -->|Atomic Lua State| Redis["Redis Cluster (Active Rooms)"]
    RoomSvc -->|CSPRNG| Dice["Server Dice Engine"]
    RoomSvc -->|Outbox / Events| Kafka["Kafka (Turn Events)"]
    RoomSvc -->|Durable Write| PG["PostgreSQL (Rooms & Audit Log)"]
    Kafka --> WS
    Kafka --> TimerSvc["AFK Turn Timer Worker"]
```

### End-to-End Turn Flow
1. Active player sends `POST /v1/rooms/{room_id}/roll` with `Idempotency-Key` and `If-Match: "v12"`.
2. `Room Service` validates turn ownership and `version` via Redis Lua script, generates a server-side dice roll, computes `(new_pos, jump_applied, status)`, and increments `version` to `13`.
3. State + Outbox event are written atomically; `WS Gateway` fans out `TurnCompleted` to all players in `room_id`.
4. React clients animate token movement step-by-step (start -> rolled cell -> snake/ladder slide) using the authoritative server payload.

---

## 5. API Design

### Create Room
`POST /v1/rooms`
```json
{
  "board_size": 100,
  "overshoot_rule": "BOUNCE_BACK",
  "num_dice": 1,
  "jumps": [
    { "start": 4, "end": 25 },
    { "start": 98, "end": 79 }
  ]
}
```
Response `201 Created` (or `422 Unprocessable Entity` if jumps contain a cycle or invalid bounds).

### Roll Dice (Idempotent + Optimistic Lock)
`POST /v1/rooms/{room_id}/roll`
Headers: `Idempotency-Key: uuid-v4`, `If-Match: "12"`
Response `200 OK`:
```json
{
  "room_id": "rm_42",
  "version": 13,
  "player_id": "u_2",
  "dice_roll": 5,
  "from_pos": 20,
  "landed_pos": 25,
  "final_pos": 48,
  "jump_applied": { "type": "LADDER", "start": 25, "end": 48 },
  "next_player_id": "u_3",
  "status": "IN_PROGRESS"
}
```

### Fetch Turn History (Cursor Pagination)
`GET /v1/rooms/{room_id}/turns?cursor=0&limit=50`

---

## 6. Database Schema & Indexes

### PostgreSQL
```sql
CREATE TABLE rooms (
    room_id        UUID PRIMARY KEY,
    board_size     INT NOT NULL CHECK (board_size BETWEEN 10 AND 500),
    overshoot_rule VARCHAR(16) NOT NULL,
    num_dice       SMALLINT NOT NULL DEFAULT 1,
    jumps_json     JSONB NOT NULL,
    status         VARCHAR(16) NOT NULL,
    winner_id      UUID,
    version        INT NOT NULL DEFAULT 0,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_rooms_active ON rooms (status, created_at DESC) WHERE status IN ('WAITING', 'IN_PROGRESS');

CREATE TABLE turn_events (
    room_id        UUID NOT NULL REFERENCES rooms(room_id),
    turn_seq       INT NOT NULL,
    player_id      UUID NOT NULL,
    dice_roll      SMALLINT NOT NULL,
    from_pos       INT NOT NULL,
    final_pos      INT NOT NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (room_id, turn_seq)
);
```

### Redis
- `room:{room_id}` (Hash/JSON, `TTL = 12h`): jump lookup map, player positions, turn queue, `version`, `status`.
- `idem:{room_id}:{key}` (`TTL = 5m`): cached roll response so network retries return the exact same dice roll instead of rolling twice!

---

## 7. Deep Dives & Failure Modes

### 1. Idempotent Dice Rolls (Preventing Double-Roll Exploits)
- **Problem**: If a player's mobile network drops after the server rolls `1` (bad roll) and the client retries `POST /roll`, a naive server would roll again.
- **Solution**: Mandatory `Idempotency-Key` + `If-Match: version`. The first request caches the `TurnEvent` in Redis under `idem:{room_id}:{key}` and advances `version`. Any retry either hits the idempotency cache (returning the original `1`) or fails with `409 Conflict` if the turn already moved on.

### 2. Cycle-Free Board Validation
- **Problem**: User-created boards could accidentally place a Ladder `10 -> 40` and a Snake `40 -> 10`, causing an infinite loop during jump resolution.
- **Solution**: Model jumps as a directed graph where each cell has out-degree <= 1. At board creation, run a `O(V + E)` DFS 3-color cycle check (`UNVISITED / VISITING / VISITED`) and reject any cyclic configuration with `422`.

### 3. React Frontend Animation & State Sync
- **Server-Authoritative State**: React never computes dice rolls locally. On receiving `TurnCompleted` (`from_pos -> landed_pos -> final_pos`), the UI queues a two-phase CSS/Canvas animation: (1) hop cell-by-cell from `from_pos` to `landed_pos`, then (2) slide along the snake/ladder SVG path to `final_pos`.
- **Catch-up on Tab Switch**: If a user returns from background, React compares `localVersion` vs `serverVersion` and snaps directly to `final_pos` if more than 1 turn behind.

---

## 8. Observability & Tradeoffs

### Metrics & Alerts
- `sal_roll_latency_ms` (p99 < 60 ms)
- `sal_dice_distribution_chi_square` (periodic statistical check to verify RNG uniformity)
- `sal_afk_timeouts_total`

### Tradeoffs
| Decision | Option Chosen | Alternative | Tradeoff |
|---|---|---|---|
| Turn Queue | Redis List / Server Deque | Client-tracked turns | Server-owned queue guarantees strict turn order and easy AFK skipping. |
| Jump Resolution | Iterative chain with cycle-free guarantee | Single-jump only | Chained jumps are fun and safe once DFS cycle validation runs at board creation. |
