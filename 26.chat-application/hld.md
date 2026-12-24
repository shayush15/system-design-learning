# Chat Application — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design a real-time messaging app (WhatsApp / Slack style) supporting 1:1 and group chats, offline message queuing, delivery/read receipts, and online presence.

## 2. Capacity Estimation
- **50M DAU**, avg 40 messages/day → **2B messages/day** (`~23K avg / ~100K peak msg/sec`).
- **Concurrent WebSockets:** ~25M online → ~500 WebSocket pods (50K conns/pod).
- **Storage:** `2B × 200 B ≈ 400 GB/day` → **Cassandra / ScyllaDB** partitioned by `(conversation_id, bucket)` clustered by `message_id DESC` (Snowflake ID).

## 3. High-Level Architecture
```mermaid
graph TD
    A[Sender - React] <-->|WSS| GW1[WS Gateway 1]
    B[Recipient - React] <-->|WSS| GW2[WS Gateway 2]
    GW1 --> ChatSvc[Chat Service]
    ChatSvc -->|Persist| MsgDB[(Cassandra - Messages)]
    ChatSvc -->|Lookup user_id -> GW| Redis[(Redis Session + Presence)]
    ChatSvc -->|Route to GW2| PubSub[Redis PubSub / Kafka]
    PubSub --> GW2
    ChatSvc -.->|If Offline| Push[APNs / FCM Push]
```

## 4. Deep Dives & Failure Modes
1. **Message Ordering (Snowflake IDs):** Assign time-ordered 64-bit Snowflake IDs on the server (or per-conversation sequence) so clients never rely on skewed device clocks.
2. **Offline Delivery & Sync:** If recipient has no active WebSocket in Redis, trigger Push notification; on reconnect, client sends `GET /messages?after_id=<last_seen_id>` to catch up cleanly.
3. **Presence Heartbeats (Avoid Thundering Herd):** Clients ping every 30s (`SET presence:u1 1 EX 45`); fan out presence only to open chat tabs or on-demand, not all 500 contacts!
4. **React Frontend UX:** Optimistic message send (`status: SENDING`) keyed by `client_msg_id` (deduplicated when server ACK returns), auto-scroll anchor, and virtualized message list.
