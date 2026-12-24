import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from service import AuctionService


class TestAuction(unittest.TestCase):
    def test_anti_snipe_and_concurrent_bids(self):
        svc = AuctionService(anti_snipe_seconds=60)
        t0 = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
        end = t0 + timedelta(minutes=5)
        auc = svc.create_auction("s1", "Watch", Decimal("100.00"), Decimal("10.00"), end)

        def bid(i: int):
            try:
                return svc.place_bid(auc.auction_id, f"b{i}", Decimal("100.00"), now=t0)
            except ValueError:
                return None

        with ThreadPoolExecutor(max_workers=10) as pool:
            wins = [b for b in pool.map(bid, range(10)) if b is not None]
        self.assertEqual(len(wins), 1)

        # Bid 10s before end triggers anti-snipe extension
        t_snipe = end - timedelta(seconds=10)
        svc.place_bid(auc.auction_id, "sniper", Decimal("110.00"), now=t_snipe)
        self.assertGreater(auc.ends_at, end)


if __name__ == "__main__":
    unittest.main()
