from datetime import datetime, timedelta, timezone
from decimal import Decimal
from service import AuctionService


def run_demo() -> None:
    print("=== Online Auction Simulation ===")
    svc = AuctionService()
    t0 = datetime.now(timezone.utc)
    auc = svc.create_auction("seller1", "Vintage Camera", Decimal("100.00"), Decimal("10.00"), t0 + timedelta(minutes=5))
    svc.place_bid(auc.auction_id, "b1", Decimal("100.00"), now=t0)
    svc.place_bid(auc.auction_id, "b2", Decimal("125.00"), now=t0 + timedelta(minutes=4, seconds=40))
    print(f"Leader: {auc.highest_bidder} @ ${auc.highest_bid} | Extended ends_at: {auc.ends_at}")


if __name__ == "__main__":
    run_demo()
