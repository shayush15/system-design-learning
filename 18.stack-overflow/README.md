# 18. Stack Overflow

High-Level Design (HLD), Low-Level Design (LLD), and runnable, thread-safe Python code for **Stack Overflow** supporting Questions, Answers, Comments, Tagging, atomic Upvote/Downvote idempotency, Reputation scoring, and Search.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (capacity math, read-heavy Redis caching, Postgres + GIN/Elasticsearch, atomic vote deduplication, outbox reputation updates, React optimistic vote UX)
- [`lld.md`](lld.md) — Senior LLD guide (UML diagram, `Votable` mixin/interface, `ReputationPolicy` Strategy, Observer for reputation/badges, concurrency invariants)
- `src/` — Runnable, dependency-free Python 3.10+ implementation + tests:
  - [`enums.py`](src/enums.py) — `VoteType`, `BadgeType`
  - [`models.py`](src/models.py) — `User`, `Comment`, `Answer`, `Question`
  - [`service.py`](src/service.py) — Thread-safe `StackOverflowService` (posting, voting, accepting answers, tag/keyword search)
  - [`main.py`](src/main.py) — End-to-end Q&A, voting, and accept-answer simulation
  - [`test_stack_overflow.py`](src/test_stack_overflow.py) — `unittest` suite

## Run Locally
```bash
cd "18.stack-overflow/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
