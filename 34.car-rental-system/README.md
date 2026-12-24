# 34. Car Rental System

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for a **Car Rental System** supporting Vehicle inventory, interval-overlap reservation prevention, `Decimal` daily + insurance pricing, and Pickup/Return lifecycle.

## Contents
- [`hld.md`](hld.md), [`lld.md`](lld.md), `src/` (`enums.py`, `models.py`, `service.py`, `main.py`, `test_car_rental.py`)

## Run Locally
```bash
cd "34.car-rental-system/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
