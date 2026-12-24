# 37. Online Food Delivery Service (DoorDash / Swiggy)

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for an **Online Food Delivery Service** supporting Restaurant Menus, Order State Machine (`PLACED → CONFIRMED → PREPARING → PICKED_UP → DELIVERED`), Nearest-Courier Dispatch Strategy, and Live Location tracking.

## Contents
- [`hld.md`](hld.md), [`lld.md`](lld.md), `src/` (`enums.py`, `models.py`, `service.py`, `main.py`, `test_food_delivery.py`)

## Run Locally
```bash
cd "37.food-delivery-service/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
