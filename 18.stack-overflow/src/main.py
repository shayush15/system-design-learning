from enums import VoteType
from service import StackOverflowService


def run_demo() -> None:
    print("=== Stack Overflow Simulation ===")
    svc = StackOverflowService()
    alice = svc.register_user("Alice")
    bob = svc.register_user("Bob")

    q = svc.ask_question(alice.user_id, "How to avoid Redis race?", "GET then SET loses updates.", ["redis", "concurrency"])
    ans = svc.add_answer(bob.user_id, q.post_id, "Use an atomic Lua script via EVALSHA.")
    svc.vote_post(alice.user_id, ans.post_id, VoteType.UP)
    svc.accept_answer(alice.user_id, q.post_id, ans.post_id)
    print(f"Answer score: {ans.vote_score} | Accepted: {ans.is_accepted} | Bob rep: {bob.reputation}")


if __name__ == "__main__":
    run_demo()
