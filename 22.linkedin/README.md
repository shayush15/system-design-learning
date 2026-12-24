# 22. LinkedIn

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for **LinkedIn** supporting Member Profiles, Connection Request state machine (`PENDING → ACCEPTED / REJECTED`), 2nd-degree BFS connection recommendations, Job Postings & Applications, and Feed posts.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (social graph partitioning, BFS 2nd-degree connections, job search + application pipeline, feed ranking)
- [`lld.md`](lld.md) — Senior LLD guide (UML diagram, ConnectionRequest state, Graph traversal, JobBoard)
- `src/` — Runnable Python 3.10+ implementation + tests (`enums.py`, `models.py`, `service.py`, `main.py`, `test_linkedin.py`)

## Run Locally
```bash
cd "22.linkedin/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
