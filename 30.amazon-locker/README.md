# 30. Amazon Locker

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for **Amazon Locker** supporting Locker compartment sizing (`SMALL`, `MEDIUM`, `LARGE`), OTP pickup verification with expiry, and thread-safe atomic slot assignment/release.

## Contents
- [`hld.md`](hld.md), [`lld.md`](lld.md), `src/` (`enums.py`, `models.py`, `service.py`, `main.py`, `test_locker.py`)

## Run Locally
```bash
cd "30.amazon-locker/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
