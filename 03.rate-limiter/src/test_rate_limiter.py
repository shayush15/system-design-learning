import unittest
from concurrent.futures import ThreadPoolExecutor
from models import FailPolicy, RateLimitConfig, RateLimitResult, RateLimitType, User
from service import RateLimiterService
from storage import InMemoryAtomicStore, IRateLimitStore


class FakeClock:
    def __init__(self, start: float = 1000.0):
        self.now = start

    def __call__(self) -> float:
        return self.now


class BrokenStore(IRateLimitStore):
    def _boom(self):
        raise ConnectionError("Redis cluster unreachable")

    def token_bucket(self, key, config, now): self._boom()
    def leaky_bucket(self, key, config, now): self._boom()
    def fixed_window(self, key, config, now): self._boom()
    def sliding_window_log(self, key, config, now): self._boom()
    def sliding_window_counter(self, key, config, now): self._boom()


class TestRateLimiter(unittest.TestCase):
    def test_token_bucket_burst_refill_and_headers(self):
        clock = FakeClock(100.0)
        svc = RateLimiterService(InMemoryAtomicStore(), clock=clock)
        user = User("u1")
        cfg = RateLimitConfig(max_requests=2, window_seconds=10)

        self.assertTrue(svc.allow_request(user, "/x", RateLimitType.TOKEN_BUCKET, cfg).allowed)
        self.assertTrue(svc.allow_request(user, "/x", RateLimitType.TOKEN_BUCKET, cfg).allowed)
        blocked = svc.allow_request(user, "/x", RateLimitType.TOKEN_BUCKET, cfg)
        self.assertFalse(blocked.allowed)
        headers = blocked.to_http_headers()
        self.assertIn("Retry-After", headers)
        self.assertEqual(headers["X-RateLimit-Remaining"], "0")

        clock.now += 5.0  # Refills 1 token
        self.assertTrue(svc.allow_request(user, "/x", RateLimitType.TOKEN_BUCKET, cfg).allowed)

    def test_leaky_bucket_smooth_drain(self):
        clock = FakeClock(200.0)
        svc = RateLimiterService(InMemoryAtomicStore(), clock=clock)
        user = User("u2")
        cfg = RateLimitConfig(max_requests=2, window_seconds=10)

        self.assertTrue(svc.allow_request(user, "/x", RateLimitType.LEAKY_BUCKET, cfg).allowed)
        self.assertTrue(svc.allow_request(user, "/x", RateLimitType.LEAKY_BUCKET, cfg).allowed)
        self.assertFalse(svc.allow_request(user, "/x", RateLimitType.LEAKY_BUCKET, cfg).allowed)

        clock.now += 5.0  # 1 unit leaked out
        self.assertTrue(svc.allow_request(user, "/x", RateLimitType.LEAKY_BUCKET, cfg).allowed)

    def test_sliding_window_prevents_boundary_burst(self):
        clock = FakeClock(1009.0)
        svc = RateLimiterService(InMemoryAtomicStore(), clock=clock)
        user = User("u3")
        cfg = RateLimitConfig(max_requests=2, window_seconds=10)

        for _ in range(2):
            self.assertTrue(svc.allow_request(user, "/a", RateLimitType.FIXED_WINDOW, cfg).allowed)
            self.assertTrue(svc.allow_request(user, "/a", RateLimitType.SLIDING_WINDOW_COUNTER, cfg).allowed)
            self.assertTrue(svc.allow_request(user, "/a", RateLimitType.SLIDING_WINDOW_LOG, cfg).allowed)

        clock.now = 1011.0  # Only 2 seconds after the burst
        self.assertTrue(svc.allow_request(user, "/a", RateLimitType.FIXED_WINDOW, cfg).allowed)
        self.assertFalse(svc.allow_request(user, "/a", RateLimitType.SLIDING_WINDOW_COUNTER, cfg).allowed)
        self.assertFalse(svc.allow_request(user, "/a", RateLimitType.SLIDING_WINDOW_LOG, cfg).allowed)

    def test_fail_open_vs_fail_closed(self):
        svc = RateLimiterService(BrokenStore(), clock=FakeClock(500.0))
        user = User("u4")
        cfg = RateLimitConfig(max_requests=5, window_seconds=60)

        open_res = svc.allow_request(user, "/catalog", RateLimitType.TOKEN_BUCKET, cfg, FailPolicy.FAIL_OPEN)
        self.assertTrue(open_res.allowed)
        self.assertTrue(open_res.degraded)

        closed_res = svc.allow_request(user, "/otp", RateLimitType.TOKEN_BUCKET, cfg, FailPolicy.FAIL_CLOSED)
        self.assertFalse(closed_res.allowed)
        self.assertTrue(closed_res.degraded)

    def test_concurrent_requests_atomic(self):
        svc = RateLimiterService(InMemoryAtomicStore(), clock=FakeClock(1000.0))
        user = User("u_hot")
        cfg = RateLimitConfig(max_requests=5, window_seconds=60)

        def hit(_):
            return svc.allow_request(user, "/checkout", RateLimitType.TOKEN_BUCKET, cfg).allowed

        with ThreadPoolExecutor(max_workers=20) as pool:
            outcomes = list(pool.map(hit, range(25)))
        self.assertEqual(outcomes.count(True), 5)
        self.assertEqual(outcomes.count(False), 20)


if __name__ == "__main__":
    unittest.main()
