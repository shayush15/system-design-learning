# Online Stock Exchange — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design an electronic stock exchange matching Limit and Market orders with deterministic price-time priority, ultra-low latency, and real-time order book streaming.

## 2. Capacity Estimation
- **100K+ orders/sec** across top symbols; matching latency target **< 1 ms** in-memory!

## 3. High-Level Architecture
```mermaid
graph TD
    Trader[Trading Client - React / FIX] -->|Orders| GW[Order Gateway]
    GW -->|Partition by Symbol| Seq[Sequencer / Kafka]
    Seq --> Match[Matching Engine - 1 Thread per Symbol]
    Match -->|Trades| Clearing[Clearing & Ledger DB]
    Match -->|L2 Order Book Updates| MktData[Market Data WS Broadcaster]
    MktData --> Trader
```

## 4. Deep Dives & Failure Modes
1. **Single-Threaded Deterministic Matching per Symbol:** Partition matching engines by `symbol` (`AAPL`, `MSFT`). A single thread per symbol processes an in-memory `OrderBook` with **zero lock contention**, replaying from an append-only event log on failover!
2. **Price-Time Priority:** Buy bids use a max-heap `(-price, seq, order)`; Sell asks use a min-heap `(price, seq, order)`.
3. **Exact `Decimal` Pricing:** Never use floats for tick prices or trade notional values.
4. **React Trading Terminal UX:** Throttle L2 order book depth renders via `requestAnimationFrame` (100ms batching) to keep 60fps under heavy tick bursts.
