# Online Auction System — High-Level Design (HLD)

## 1. Problem Statement & Capacity
Design an eBay-style live auction platform handling last-second bidding wars ("sniping") with strict consistency on the winning bid.

## 2. High-Level Architecture & Deep Dives
```mermaid
graph TD
    Client[React Bidding UI] <-->|WSS Live Bids| WSGW[WebSocket Gateway]
    Client -->|POST /auctions/{id}/bids| GW[API Gateway]
    GW --> BidSvc[Bidding Service]
    BidSvc -->|OCC version / Redis Lua| DB[(PostgreSQL + Outbox)]
    Outbox --> PubSub[Redis PubSub] --> WSGW
```
1. **Strict Monotonic Bids (OCC):** `UPDATE auctions SET highest_bid = $1, highest_bidder = $2, version = version + 1 WHERE id = $3 AND version = $4 AND $1 >= highest_bid + min_increment` — zero lost updates under 1,000 concurrent bids!
2. **Anti-Sniping Auto-Extend:** If a valid bid arrives in the final 60 seconds, extend `ends_at` by +60s so snipers can't win by exploiting network jitter.
3. **React UX:** WebSocket live bid ticker + optimistic button disable while bid is in-flight.
