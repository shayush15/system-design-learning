# 19. Social Network

High-Level Design (HLD), Low-Level Design (LLD), and runnable, thread-safe Python code for a **Social Network** (posts, friend/follow graph, privacy visibility, likes/comments, and Hybrid Fan-out News Feed).

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (capacity math, Hybrid Fan-out-on-Write vs Fan-out-on-Read for celebrities, Redis feed timelines, cursor pagination, React infinite-scroll feed UX)
- [`lld.md`](lld.md) — Senior LLD guide (UML diagram, `FeedGenerationStrategy`, Privacy visibility, Observer notifications)
- `src/` — Runnable Python 3.10+ implementation + tests (`enums.py`, `models.py`, `service.py`, `main.py`, `test_social_network.py`)

## Run Locally
```bash
cd "19.social-network/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
