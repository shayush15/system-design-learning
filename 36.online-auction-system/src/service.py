import threading
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from enums import AuctionStatus
from models import Auction, Bid


class AuctionService:
    def __init__(self, anti_snipe_seconds: int = 60):
        self._lock = threading.Lock()
        self._auctions: dict[str, Auction] = {}
        self._anti_snipe = timedelta(seconds=anti_snipe_seconds)

    def create_auction(
        self,
        seller_id: str,
        title: str,
        starting_price: Decimal,
        min_increment: Decimal,
        ends_at: datetime,
    ) -> Auction:
        auc = Auction(seller_id, title, starting_price, min_increment, ends_at)
        with self._lock:
            self._auctions[auc.auction_id] = auc
        return auc

    def place_bid(
        self,
        auction_id: str,
        bidder_id: str,
        amount: Decimal,
        now: datetime | None = None,
    ) -> Bid:
        ts = now or datetime.now(timezone.utc)
        amt = amount.quantize(Decimal("0.01"))
        with self._lock:
            auc = self._auctions[auction_id]
            if auc.status != AuctionStatus.OPEN or ts >= auc.ends_at:
                raise ValueError("Auction is closed")
            if bidder_id == auc.seller_id:
                raise ValueError("Seller cannot bid on own auction")
            min_required = auc.starting_price if auc.highest_bid is None else (auc.highest_bid + auc.min_increment)
            if amt < min_required:
                raise ValueError(f"Bid must be >= {min_required}")
            bid = Bid(bidder_id, amt, ts)
            auc.highest_bid = amt
            auc.highest_bidder = bidder_id
            auc.bids.append(bid)
            # Anti-sniping auto-extend
            if (auc.ends_at - ts) <= self._anti_snipe:
                auc.ends_at = ts + self._anti_snipe
            return bid

    def close_auction(self, auction_id: str) -> Auction:
        with self._lock:
            auc = self._auctions[auction_id]
            auc.status = AuctionStatus.CLOSED
            return auc
