# 26. Chat Application (WhatsApp / Slack)

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for a **Chat Application** supporting 1:1 & Group chats, persistent message ordering, Delivery/Read receipts (`SENT → DELIVERED → READ`), and User Presence.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (WebSocket gateways, Redis session mapping, Cassandra/ScyllaDB message store, Snowflake IDs, presence heartbeats, React chat UI)
- [`lld.md`](lld.md) — Senior LLD guide (UML diagram, `Conversation`, `Message`, `ReceiptStatus`, `ChatService`)
- `src/` — Runnable Python 3.10+ implementation + tests (`enums.py`, `models.py`, `service.py`, `main.py`, `test_chat.py`)

## Run Locally
```bash
cd "26.chat-application/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
