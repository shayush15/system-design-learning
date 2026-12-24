# 38. Ride Hailing Service (Uber / Lyft)

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for a **Ride Hailing Service** supporting Driver Geo-Matching, **Surge Pricing Strategy** (`Decimal`), **Atomic Ride Acceptance** (no double-matching a driver), and Trip Lifecycle (`REQUESTED → MATCHED → IN_PROGRESS → COMPLETED`).

## Contents
- [`hld.md`](hld.md), [`lld.md`](lld.md), `src/` (`enums.py`, `models.py`, `service.py`, `main.py`, `test_ride_hailing.py`)

## Run Locally
```bash
cd "38.ride-hailing-service/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
