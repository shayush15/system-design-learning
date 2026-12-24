# 28. Payment Gateway (Stripe / Razorpay)

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for a **Payment Gateway** supporting **Idempotent Charges**, **Double-Entry Ledger**, **Payment State Machine** (`INITIATED → AUTHORIZED → CAPTURED / FAILED / REFUNDED`), **PSP Router Strategy**, and **Signed Webhook Verification**.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (double-entry ledger, idempotency keys, outbox webhooks, reconciliation jobs, PCI-DSS tokenization, React Stripe Elements UX)
- [`lld.md`](lld.md) — Senior LLD guide (UML diagram, `PaymentProvider` Adapter, State guards, `Decimal` ledger entries)
- `src/` — Runnable Python 3.10+ implementation + tests (`enums.py`, `models.py`, `providers.py`, `service.py`, `main.py`, `test_payment_gateway.py`)

## Run Locally
```bash
cd "28.payment-gateway/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
