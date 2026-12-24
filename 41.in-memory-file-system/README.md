# 41. In-Memory File System

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for an **In-Memory File System** using the **Composite Pattern** (`FSNode`, `DirectoryNode`, `FileNode`) supporting `mkdir -p`, `ls`, `add_content`, `read_content`, `rm`, and `mv`.

## Contents
- [`hld.md`](hld.md), [`lld.md`](lld.md), `src/` (`nodes.py`, `filesystem.py`, `main.py`, `test_fs.py`)

## Run Locally
```bash
cd "41.in-memory-file-system/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
