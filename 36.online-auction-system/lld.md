# Online Auction System — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class AuctionService {
        +create_auction(title, start_price, min_inc, ends_at) Auction
        +place_bid(auction_id, bidder_id, Decimal amount, now) Bid
        +close_auction(auction_id, now) Auction
    }
```

## 2. Runnable Code Layout (`36.online-auction-system/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_auction.py`](src/test_auction.py)
