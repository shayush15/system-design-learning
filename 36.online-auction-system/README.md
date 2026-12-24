# 36. Online Auction System

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for an **Online Auction System** supporting minimum bid increments, **OCC / atomic highest-bid protection**, **Auto-Extend (anti-sniping)**, and Observer live-bid notifications.

## Contents
- [`hld.md`](hld.md), [`lld.md`](lld.md), `src/` (`enums.py`, `models.py`, `service.py`, `main.py`, `test_auction.py`)

## Run Locally
```bash
cd "36.online-auction-system/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
