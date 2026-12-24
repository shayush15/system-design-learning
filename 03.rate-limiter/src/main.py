from models import FailPolicy, RateLimitConfig, RateLimitType, User, UserTier
from service import RateLimiterService
from storage import InMemoryAtomicStore


class FakeClock:
    def __init__(self, start: float = 1000.0):
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def run_demo() -> None:
    print("=== Rate Limiter Simulation ===")
    clock = FakeClock(1000.0)
    store = InMemoryAtomicStore()
    service = RateLimiterService(store=store, clock=clock, default_fail_policy=FailPolicy.FAIL_OPEN)

    free_user = User(user_id="usr_42", tier=UserTier.FREE)
    cfg = RateLimitConfig(max_requests=3, window_seconds=10)

    print("\n--- Token Bucket (3 req / 10s) ---")
    for i in range(1, 5):
        res = service.allow_request(free_user, "GET:/search", RateLimitType.TOKEN_BUCKET, cfg)
        status = "200 OK" if res.allowed else "429 Too Many Requests"
        print(f"Req {i}: {status} | headers={res.to_http_headers()}")

    clock.advance(4.0)  # Refills ~1.2 tokens
    res = service.allow_request(free_user, "GET:/search", RateLimitType.TOKEN_BUCKET, cfg)
    print(f"After +4s refill: allowed={res.allowed} | remaining={res.remaining}")

    print("\n--- Boundary Burst Demo: Fixed Window vs Sliding Window Counter ---")
    bw_clock = FakeClock(1000.0)
    bw_service = RateLimiterService(InMemoryAtomicStore(), clock=bw_clock)
    bw_cfg = RateLimitConfig(max_requests=2, window_seconds=10)
    alice = User("alice")

    # 2 requests at t=1009 (end of window 100)
    bw_clock.now = 1009.0
    for _ in range(2):
        bw_service.allow_request(alice, "/api", RateLimitType.FIXED_WINDOW, bw_cfg)
        bw_service.allow_request(alice, "/api", RateLimitType.SLIDING_WINDOW_COUNTER, bw_cfg)

    # Move just 2 seconds later into window 101 (t=1011)
    bw_clock.now = 1011.0
    fw = bw_service.allow_request(alice, "/api", RateLimitType.FIXED_WINDOW, bw_cfg)
    swc = bw_service.allow_request(alice, "/api", RateLimitType.SLIDING_WINDOW_COUNTER, bw_cfg)
    print(f"At t=1011 (2s after 2 reqs): FixedWindow allowed={fw.allowed} (allows boundary burst!)")
    print(f"At t=1011 (2s after 2 reqs): SlidingWindowCounter allowed={swc.allowed} (smoothed!)")


if __name__ == "__main__":
    run_demo()
