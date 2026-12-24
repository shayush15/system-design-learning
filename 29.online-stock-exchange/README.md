# 29. Online Stock Exchange

High-Level Design (HLD), Low-Level Design (LLD), and runnable, thread-safe Python code for an **Online Stock Exchange** featuring a **Price-Time Priority Limit Order Book** (`heapq` buy/sell heaps), Market & Limit orders, partial fills, order cancellation, and Trade execution history.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (deterministic single-threaded matching engine per symbol, Aeron/disruptor log, WebSocket market data feed)
- [`lld.md`](lld.md) — Senior LLD guide (UML diagram, Max-Heap Bids / Min-Heap Asks + FIFO sequence, partial fills, `Decimal` prices)
- `src/` — Runnable Python 3.10+ implementation + tests (`enums.py`, `models.py`, `order_book.py`, `exchange.py`, `main.py`, `test_exchange.py`)

## Run Locally
```bash
cd "29.online-stock-exchange/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
