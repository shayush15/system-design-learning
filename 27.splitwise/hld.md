# Splitwise — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design an expense-sharing app supporting groups, equal/exact/percent splits, multi-currency or exact decimal balances, and simplified "who owes whom" settlements.

## 2. Capacity Estimation
- **10M DAU**, **20M expenses/day** (~230 avg / ~1,200 peak QPS).
- Fits cleanly in **PostgreSQL** (ACID ledger) + **Redis** cache for pre-computed group balance summaries.

## 3. High-Level Architecture
```mermaid
graph TD
    Client[React Web / Mobile] -->|POST /expenses - Idempotency-Key| GW[API Gateway]
    GW --> ExpSvc[Expense Service]
    ExpSvc -->|ACID Ledger + Outbox| DB[(PostgreSQL)]
    Outbox --> Kafka[Kafka]
    Kafka --> Simplifier[Debt Simplification Worker]
    Simplifier --> Redis[(Redis - Group Balances)]
```

## 4. Deep Dives & Failure Modes
1. **Exact Decimal & Penny Rounding:** Store amounts as `NUMERIC(12,2)` (or integer cents). Distribute remainder pennies deterministically (e.g. `$10.00 / 3 → [$3.34, $3.33, $3.33]`) so `sum(splits) == total` **always** holds!
2. **Debt Simplification:** Compute net balance per member (`total_paid - total_owed`), then greedily match largest creditor with largest debtor (`O(N log N)` with heaps) to minimize total settlement transactions.
3. **React Frontend UX:** Live validation showing remaining amount/percent before enabling Submit, optimistic group balance refresh.
