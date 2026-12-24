# High-Level Design: ATM System

## 1. Problem Statement & Clarifying Questions

Design a globally distributed ATM backend & terminal controller supporting cash withdrawals, balance inquiries, PIN verification, and cash cassette management.

1. **Q: Are we designing only the physical ATM software or also the bank switch & ledger?**
   **A:** Both—the terminal state machine (local hardware orchestration) and the backend ATM Switch + Core Banking Ledger that enforces ACID balances and idempotency.
2. **Q: What happens if the bank debits the account, but the physical cash dispenser jams mid-dispense?**
   **A:** The terminal must send a deterministic reversal/compensation request using the original `idempotency_key` (Saga pattern). If the terminal loses network before confirming, a reconciliation job + hardware sensor log resolves the in-doubt transaction.
3. **Q: Must we support multi-bank (interchange) cards via networks like Visa/Mastercard/NPCI?**
   **A:** Yes, the ATM Switch routes on-us transactions to our Core Ledger and off-us transactions to the Card Network Gateway using ISO-8583 / REST-JSON adapters.
4. **Q: What are the latency and consistency requirements?**
   **A:** Strong consistency (serializable/row-locked balance updates) for withdrawals; p99 authorization latency < 500 ms.

---

## 2. Back-of-the-Envelope Capacity Estimation

- **Scale Assumptions:** 100,000 ATMs, 50M active cardholders, 10M transactions/day (withdrawals + balance checks).
- **Average QPS:** `10,000,000 / 86,400 ≈ 116 QPS`.
- **Peak QPS (5x during payday/evening):** `~580 QPS` (design for `2,000 QPS` headroom).
- **Storage per Year:**
  - Transaction ledger row ≈ 512 bytes.
  - `10M/day * 365 * 512 B ≈ 1.87 TB/year` (hot 90 days ≈ 460 GB; cold archived to S3/Parquet).
- **Redis RAM (Idempotency + Session + ATM Heartbeats):**
  - 24h idempotency keys: `10M * 256 B ≈ 2.56 GB`.
  - 100K ATM cassette/status hashes: `100K * 2 KB ≈ 200 MB`.
  - Total Redis footprint: `< 4 GB` (easily fits in a single HA Redis cluster).

---

## 3. Requirements

### Functional
- Insert card, verify PIN (max 3 retries before card lock/capture).
- Check account balance and withdraw cash in supported denominations (2000, 500, 100).
- Hardware cassette tracking & low-cash / out-of-service alerts.
- Automatic ledger reversal if physical cash dispense fails/jams.

### Non-Functional
- **Strong Consistency:** Zero double-spend or phantom debits.
- **Idempotency:** Safe retries on network timeouts between ATM terminal and ATM Switch.
- **Availability:** 99.99% for ATM Switch; graceful `OutOfService` transition on hardware fault.
- **Security:** PCI-DSS compliance, PIN block encryption (HSM), TLS + mTLS for terminal-to-switch communication.

---

## 4. High-Level Architecture

```mermaid
graph TD
    Terminal["ATM Terminal (State Machine + Hardware HAL)"] -->|mTLS / gRPC| Gateway["API Gateway / ATM Switch"]
    Gateway -->|Verify PIN Block| HSM["HSM Service"]
    Gateway -->|Check/Store Key| Redis["Redis (Idempotency + Terminal Heartbeat)"]
    Gateway -->|Debit / Reverse| Ledger["Core Banking Ledger (PostgreSQL)"]
    Gateway -->|Off-Us Routing| Network["Card Network (ISO-8583)"]
    Ledger -->|Outbox Event| Kafka["Kafka (Audit, Alerts, Reconciliation)"]
    Kafka --> Recon["Reconciliation & Cash Replenishment Worker"]
```

### End-to-End Withdrawal Flow
1. Terminal reads card track & encrypted PIN block, sends `POST /v1/atm/withdraw` with `Idempotency-Key: <uuid>`.
2. ATM Switch checks Redis/Postgres idempotency table; if cached result exists, returns it immediately.
3. Switch validates PIN via HSM (increments failure counter; locks card at 3).
4. Switch executes `BEGIN; SELECT ... FOR UPDATE` on `accounts`, inserts `DEBIT` ledger entry (`PENDING_DISPENSE`), commits.
5. Terminal runs hardware Chain of Responsibility (`2000 -> 500 -> 100`) to dispense cash.
6. **Happy path:** Terminal sends `POST /v1/atm/confirm` -> ledger entry marked `COMPLETED`.
7. **Jam path:** Terminal catches `DispenserJamError`, sends `POST /v1/atm/reverse` -> Switch atomically credits account with a `REVERSAL` ledger entry.

---

## 5. API Design

### `POST /v1/atm/withdraw`
Headers: `Idempotency-Key: 550e8400-e29b-41d4-a716-446655440000`
```json
{
  "atm_id": "ATM-BLR-042",
  "card_token": "tok_998123",
  "pin_block": "enc_hsm_block",
  "amount": "2600.00",
  "currency": "INR"
}
```
Response `200 OK`:
```json
{
  "transaction_id": "txn_01J8X9",
  "status": "AUTHORIZED",
  "new_balance": "17400.00"
}
```

### `POST /v1/atm/reverse`
Headers: `Idempotency-Key: 550e8400-e29b-41d4-a716-446655440000-rev`
```json
{
  "transaction_id": "txn_01J8X9",
  "reason": "DISPENSER_JAM",
  "dispensed_amount": "0.00"
}
```

### `GET /v1/atm/{atm_id}/ledger?cursor=<opaque>&limit=50`
Cursor-based pagination ordered by `(created_at DESC, id DESC)`.

---

## 6. Database Schema & Indexes

```sql
CREATE TABLE accounts (
    account_id      UUID PRIMARY KEY,
    balance         NUMERIC(18, 2) NOT NULL CHECK (balance >= 0),
    currency        CHAR(3) NOT NULL,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE cards (
    card_number     VARCHAR(32) PRIMARY KEY,
    account_id      UUID NOT NULL REFERENCES accounts(account_id),
    pin_hash        TEXT NOT NULL,
    failed_attempts SMALLINT NOT NULL DEFAULT 0,
    is_locked       BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE ledger_transactions (
    transaction_id  UUID PRIMARY KEY,
    idempotency_key VARCHAR(128) NOT NULL UNIQUE,
    account_id      UUID NOT NULL REFERENCES accounts(account_id),
    atm_id          VARCHAR(64) NOT NULL,
    txn_type        VARCHAR(24) NOT NULL, -- DEBIT, REVERSAL
    amount          NUMERIC(18, 2) NOT NULL,
    status          VARCHAR(24) NOT NULL, -- AUTHORIZED, COMPLETED, REVERSED
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_ledger_account_created
    ON ledger_transactions (account_id, created_at DESC, transaction_id DESC);

CREATE INDEX idx_ledger_pending_recon
    ON ledger_transactions (created_at)
    WHERE status = 'AUTHORIZED';
```

---

## 7. Deep Dives & Failure Modes

1. **Idempotency & Double-Debit Prevention:**
   Every withdrawal carries a client-generated `Idempotency-Key` stored in a `UNIQUE` column inside the same ACID transaction as the balance debit. Network retries return the original `transaction_id` and `AUTHORIZED` payload without re-debiting.
2. **Dispenser Jam & Partial Dispense (Saga Compensation):**
   Before actuating motors, the terminal performs a dry-run cassette check (`2000 -> 500 -> 100`). If a mechanical jam occurs during physical dispense, the terminal emits a `REVERSAL` for `requested_amount - actually_dispensed_amount`, transitions to `OutOfService`, and triggers a technician alert.
3. **In-Doubt Transactions (Terminal Power Loss After Debit):**
   The partial index `idx_ledger_pending_recon` lets a background Reconciliation Worker scan `AUTHORIZED` transactions older than 90 seconds, query the ATM's last hardware journal, and auto-reverse if cash was never dispensed.
4. **Admin / Monitoring UI (React):**
   Operations dashboard subscribes to Server-Sent Events (SSE) for real-time ATM state (`Idle`, `OutOfService`, low-cassette warnings) with optimistic acknowledgement of maintenance tickets.

---

## 8. Observability & Tradeoffs

- **Key Metrics:** `atm_withdraw_latency_p99`, `atm_dispenser_jam_rate`, `atm_pin_lockout_count`, `ledger_reversal_rate`, `cassette_low_water_count`.
- **Alerts:** Page on-call if `ledger_reversal_rate > 0.5%` over 5 min or if `AUTHORIZED` stuck transactions > 0 after 120s.

| Decision | Chosen | Alternative | Tradeoff |
|---|---|---|---|
| Balance Locking | Pessimistic `SELECT FOR UPDATE` | Optimistic CAS (`version`) | Slightly higher lock wait on hot accounts, zero retry storms |
| Dispense Confirmation | 2-step Debit + Confirm/Reverse | Debit after dispense | Prevents free cash if network drops mid-dispense |
| Note Breakdown | Greedy CoR (`2000->500->100`) | Dynamic Programming | O(1) for canonical denominations; DP needed only for non-canonical notes |
