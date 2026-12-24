from enums import PostVisibility
from service import SocialNetworkService


def run_demo() -> None:
    print("=== Social Network Simulation ===")
    svc = SocialNetworkService()
    alice = svc.register_user("Alice")
    bob = svc.register_user("Bob")
    svc.follow(bob.user_id, alice.user_id)

    p1 = svc.create_post(alice.user_id, "Launching our FastAPI + React system!", PostVisibility.FOLLOWERS_ONLY)
    svc.like_post(bob.user_id, p1.post_id)
    feed = svc.get_news_feed(bob.user_id)
    print(f"Bob's feed count: {len(feed)} | Top post likes: {len(feed[0].likes)}")


if __name__ == "__main__":
    run_demo()
