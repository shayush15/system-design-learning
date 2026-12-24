# 32. Amazon (E-Commerce Marketplace)

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for **Amazon** covering Product Catalog search, **Checkout Saga** (Reserve Inventory → Charge Payment → Confirm Order, with compensating rollback on failure), and Order State lifecycle.

## Contents
- [`hld.md`](hld.md), [`lld.md`](lld.md), `src/` (`enums.py`, `models.py`, `service.py`, `main.py`, `test_amazon.py`)

## Run Locally
```bash
cd "32.amazon/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
