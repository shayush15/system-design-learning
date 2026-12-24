# Task Management System — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design a collaborative Task Management System (Jira / Linear / Asana) supporting projects, nested subtasks, strict status workflows, tags, comments, filtering/search, audit history, and real-time board updates.

**Clarifying questions to ask first:**
- Target scale (DAU, tasks/org, read:write ratio)? → **1M DAU**, read-heavy (~15:1 board reads vs mutations).
- How deep can subtasks nest? → Arbitrarily deep (enforce max depth e.g. 5–10 and prevent cycles).
- Real-time collaboration needed? → **Yes** (live Kanban board updates across teammates).
- Consistency model? → **Strong consistency** on workflow transitions & parent completion (**CP**); eventual consistency acceptable for notifications & search indexing.

---

## 2. Back-of-the-Envelope Capacity Estimation
Assume **1M DAU**, **100M total tasks**, avg **10 updates/reads per user session**:
- **Writes:** ~2M task mutations/day → `~23 avg / ~150 peak QPS`.
- **Reads:** ~30M board/filter/detail reads/day → `~350 avg / ~2,000 peak QPS`.
- **Storage (Postgres):** `100M tasks × 1 KB = 100 GB` + `300M comments/logs × 500 B = 150 GB` → **~250 GB** primary data (easily handled by Postgres + read replicas for years).
- **WebSockets:** ~100K concurrent active tabs at peak → 4–5 gateway pods (20–25K conns/pod).

---

## 3. Requirements

### Functional Requirements
- Full CRUD for tasks and task lists/projects.
- Task attributes: title, description, due date, priority (`LOW`, `MEDIUM`, `HIGH`, `URGENT`), status (`TODO`, `IN_PROGRESS`, `DONE`), assignee, tags, comments.
- Subtask hierarchy: parent cannot transition to `DONE` while any descendant subtask is incomplete; reject circular dependencies.
- Workflow state machine: `TODO → IN_PROGRESS → DONE`; `DONE → TODO` (reopen). Cannot jump `TODO → DONE`.
- Immutable activity/audit history for every critical mutation.
- Filtering by status, priority, assignee, tag, due date, and text search.

### Non-Functional Requirements
- **Low Latency:** Task reads/updates p95 < **200 ms**.
- **Strong Consistency:** State transitions, subtask completion guards, and optimistic concurrency conflict checks.
- **High Availability & Scalability:** Stateless API tier, read replicas, async fan-out for notifications & search.

---

## 4. High-Level Architecture

```mermaid
graph TD
    Client[React Web / Mobile Client] -->|REST + ETag / If-Match| GW[API Gateway]
    Client <-->|WSS Board Updates| WSGW[WebSocket Gateway Cluster]

    GW --> Service[Task Service Cluster - Stateless]

    subgraph Core Data & Async Tier
        Service -->|ACID + OCC + Outbox| DB[(PostgreSQL Primary)]
        DB -.->|Async Repl| RO[(Postgres Read Replica)]
        Service -->|Board Cache| Redis[(Redis Cluster)]
        Outbox[Outbox Relay / CDC] --> DB
        Outbox --> Broker[Kafka / RabbitMQ]
    end

    Broker --> Notif[Notification Worker - Email / Slack]
    Broker --> SearchIdx[Search Indexer]
    SearchIdx --> Search[(Elasticsearch / OpenSearch)]
    Service -->|Full-Text Queries| Search
    Broker --> WSGW
```

---

## 5. API Design (REST + Cursor Pagination + Optimistic Locking)

### Update Task Status (with Optimistic Concurrency!)
- `PATCH /api/v1/tasks/{task_id}/status`
- Headers: `If-Match: "3"` (current task `version`)
```json
{ "status": "DONE" }
```
- `200 OK` (Headers: `ETag: "4"`):
```json
{ "task_id": "tsk_123", "status": "DONE", "version": 4 }
```
- Errors:
  - `409 Conflict` — stale `version` (teammate edited first) or incomplete subtasks.
  - `422 Unprocessable Entity` — illegal transition (`TODO → DONE`).

### List / Filter Tasks (Cursor-Paginated)
- `GET /api/v1/lists/{list_id}/tasks?status=IN_PROGRESS&priority=HIGH&tag=postgres&assignee_id=usr_1&limit=50&cursor=eyJ...`
- Returns `{ "items": [...], "next_cursor": "..." }` — stable under live inserts/reordering (unlike `OFFSET`).

---

## 6. Database Schema (PostgreSQL)

### `users` & `task_lists`
- `users (id PK, name, email UNIQUE, created_at)`
- `task_lists (id PK, org_id, name, created_at)`

### `tasks`
| Column | Type | Constraints / Indexes |
| :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` |
| `list_id` | `VARCHAR(36)` | `FK → task_lists(id)` |
| `parent_id` | `VARCHAR(36)` | `FK → tasks(id) NULL` |
| `assignee_id` | `VARCHAR(36)` | `FK → users(id) NULL` |
| `title` | `VARCHAR(255)` | `NOT NULL` |
| `description` | `TEXT` | `NULL` |
| `status` | `VARCHAR(20)` | `CHECK (status IN ('TODO','IN_PROGRESS','DONE'))` |
| `priority` | `VARCHAR(20)` | `NOT NULL` |
| `due_date` | `TIMESTAMPTZ` | `NULL` |
| `version` | `INT` | `NOT NULL DEFAULT 1` (OCC!) |
| `deleted_at` | `TIMESTAMPTZ` | `NULL` (soft delete for audit/undo) |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL` |

- **Composite Index (Board View):** `(list_id, status, priority, updated_at DESC) WHERE deleted_at IS NULL`
- **Assignee Index ("My Tasks"):** `(assignee_id, status, due_date) WHERE deleted_at IS NULL`
- **Subtree Lookup Index:** `(parent_id) WHERE parent_id IS NOT NULL`

### Supporting Tables
- `tags (id PK, org_id, name, UNIQUE(org_id, name))`
- `task_tags (task_id FK, tag_id FK, PRIMARY KEY(task_id, tag_id))`
- `comments (id PK, task_id FK, author_id FK, body TEXT, created_at TIMESTAMPTZ)`
- `activity_logs (id BIGSERIAL PK, task_id, actor_id, action, payload JSONB, created_at)` — **append-only**, partitioned by month.
- `outbox_events (id BIGSERIAL PK, event_type, payload JSONB, published_at NULL)`

---

## 7. Deep Dives (Senior Interview Differentiators)

### 1. Hierarchy Modeling Tradeoffs (Adjacency List vs Closure Table vs `ltree`)
- Relational hierarchy: `Users → TaskLists → Tasks → Subtasks, Comments, Tags`.
- **Adjacency List (`parent_id`):** Simplest writes & reparenting; needs recursive CTE (`WITH RECURSIVE`) for deep checks. Best default when depth is bounded (≤ 10 levels).
- **Postgres `ltree` / Materialized Path:** Fast single-query subtree reads (`path <@ 'root.child'`); reparenting requires updating descendant paths.
- **Closure Table (`task_ancestors`):** O(1) ancestor/descendant checks; heavier writes & extra storage.
- **Parent Completion Invariant:** Lock parent + check `NOT EXISTS (SELECT 1 FROM ... WHERE status != 'DONE')` inside one transaction. Enforce cycle detection before inserting `parent_id`.

### 2. Optimistic Concurrency Control (Preventing Lost Updates)
Two teammates drag or edit the same task at the same time:
```sql
UPDATE tasks
SET status = 'DONE', version = version + 1, updated_at = NOW()
WHERE id = $1 AND version = $2;
```
If `rowcount == 0`, return **`409 Conflict`** with the latest task payload so the UI can cleanly merge or revert — no long-held DB locks!

### 3. Search Strategy (Phased Approach)
- **Phase 1 (up to tens of millions of rows):** Postgres `tsvector` + **GIN index** keeps architecture simple and immediately consistent.
- **Phase 2 (fuzzy matching, facets, cross-project ranking):** Async **Transactional Outbox → Kafka → Elasticsearch/OpenSearch** worker.

### 4. Real-Time Board Sync (WebSockets + Redis Pub/Sub)
- Clients subscribe to `board:{list_id}`.
- When a task mutates, the Outbox relay publishes `{event_id, task_id, version, patch}` to Kafka/Redis Pub/Sub → WebSocket pods push to connected board viewers.
- Clients deduplicate/order updates using **`version`** (ignoring any event with `event.version <= local.version`) and fall back to refetching on reconnect.

### 5. React Frontend Architecture (Full-Stack Differentiator!)
- **Server State:** TanStack Query / SWR caches board pages by filter key (`['tasks', listId, filters]`).
- **Optimistic Drag-and-Drop:** Moving a card immediately updates the column locally with `onMutate`; if the backend returns `409 Conflict` (stale version or incomplete subtask), `onError` rolls back the snapshot and shows an actionable toast.
- **Performance:** Virtualize huge backlogs (`TanStack Virtual`), debounce search input (300 ms), cancel stale fetches with `AbortController`.

---

## 8. Observability & Tradeoffs

**Key Metrics:** API p95/p99 latency, `409 Conflict` rate (spike signals hot-task contention), outbox publish lag, WebSocket reconnect storms, search index lag.

| Decision | Chosen | Alternative | Why |
| :--- | :--- | :--- | :--- |
| Primary DB | PostgreSQL | MongoDB | Relational joins, FKs, partial indexes, recursive CTEs, ACID |
| Edit Locking | Optimistic (`version` / ETag) | Pessimistic `FOR UPDATE` | Low contention per task; zero idle locks across user think-time |
| Audit Trail | Append-only `activity_logs` | Mutable JSON column | Unbounded growth safe, queryable, compliance-ready |
| Real-Time Sync | WebSockets + Redis Pub/Sub | Short Polling | Sub-second Kanban collaboration without wasted read QPS |
| Notifications | Transactional Outbox + Queue | Sync HTTP call | Task writes stay fast & never lose events on downstream outage |
