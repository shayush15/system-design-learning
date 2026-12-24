# 43. Version Control System (Mini Git)

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for a **Content-Addressable Version Control System** supporting `init`, `add` (SHA-256 blob hashing), `commit` (immutable DAG snapshots), `branch`, `checkout`, and `log`.

## Contents
- [`hld.md`](hld.md), [`lld.md`](lld.md), `src/` (`models.py`, `vcs.py`, `main.py`, `test_vcs.py`)

## Run Locally
```bash
cd "43.version-control-system/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
