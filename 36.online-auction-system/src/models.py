import uuid
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enums import AuctionStatus


@dataclass(frozen=True)
class Bid:
    bidder_id: str
    amount: Decimal
    timestamp: datetime


@dataclass
class Auction:
    seller_id: str
    title: str
    starting_price: Decimal
    min_increment: Decimal
    ends_at: datetime
    auction_id: str = field(default_factory=lambda: f"auc_{uuid.uuid4().hex[:8]}")
    highest_bid: Decimal | None = None
    highest_bidder: str | None = None
    status: AuctionStatus = AuctionStatus.OPEN
    bids: list[Bid] = field(default_factory=list)
