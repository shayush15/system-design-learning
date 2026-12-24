# 31. Shopping Cart

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for an **E-Commerce Shopping Cart** supporting guest-to-user cart merge, stackable **Decorator** pricing/discounts (Percentage, Flat Coupon, Buy-X-Get-Y), and `Decimal` totals.

## Contents
- [`hld.md`](hld.md), [`lld.md`](lld.md), `src/` (`models.py`, `discounts.py`, `service.py`, `main.py`, `test_cart.py`)

## Run Locally
```bash
cd "31.shopping-cart/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
