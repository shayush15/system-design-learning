# Payment Gateway — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design a payment processing gateway handling merchant checkouts, multiple PSPs (Stripe, Adyen, Razorpay), refunds, idempotency, and webhook delivery.

## 2. Capacity Estimation
- **50M transactions/day** (~580 avg / ~5,000 peak TPS). Strict **ACID** consistency (**CP**).

## 3. High-Level Architecture
```mermaid
graph TD
    Client[React Checkout + Tokenized Card] -->|POST /charges + Idempotency-Key| GW[API Gateway]
    GW --> PaySvc[Payment Orchestrator]
    PaySvc -->|ACID + Double-Entry Ledger + Outbox| DB[(PostgreSQL)]
    PaySvc -->|Circuit-Broken Call| PSP[PSP Adapters: Stripe / Razorpay]
    Outbox --> Kafka[Kafka]
    Kafka --> Webhook[Merchant Webhook Dispatcher - HMAC Signed]
    Recon[Daily Settlement Reconciler] --> DB
```

## 4. Deep Dives & Failure Modes
1. **Idempotency Keys (Mandatory!):** Persist `(merchant_id, idempotency_key, request_hash, response)` uniquely. Concurrent duplicate requests return `409 In-Flight` or the exact cached response — **never** double-charge!
2. **Double-Entry Ledger:** Every charge/refund writes balanced `DEBIT` + `CREDIT` rows (`SUM(entries) == 0` invariant). Never mutate balances with `balance += amount` alone.
3. **Never Hold DB Locks Across PSP HTTP Calls:** Transition `INITIATED → PROCESSING`, commit, call PSP, then settle `CAPTURED` or `FAILED`.
4. **Reconciliation:** Hourly/daily batch compares internal ledger against PSP settlement CSVs to catch dropped webhooks.
