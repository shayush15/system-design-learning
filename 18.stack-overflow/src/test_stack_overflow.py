import unittest
from concurrent.futures import ThreadPoolExecutor
from enums import VoteType
from service import StackOverflowService


class TestStackOverflow(unittest.TestCase):
    def test_vote_toggle_accept_and_reputation(self):
        svc = StackOverflowService()
        alice = svc.register_user("Alice")
        bob = svc.register_user("Bob")
        q = svc.ask_question(alice.user_id, "Title", "Body", ["python"])
        a = svc.add_answer(bob.user_id, q.post_id, "Use Protocol")

        with self.assertRaises(ValueError):
            svc.vote_post(bob.user_id, a.post_id, VoteType.UP)

        self.assertEqual(svc.vote_post(alice.user_id, a.post_id, VoteType.UP), 1)
        self.assertEqual(bob.reputation, 11)
        # Toggle off
        self.assertEqual(svc.vote_post(alice.user_id, a.post_id, VoteType.UP), 0)
        self.assertEqual(bob.reputation, 1)

        svc.accept_answer(alice.user_id, q.post_id, a.post_id)
        self.assertTrue(a.is_accepted)
        self.assertEqual(bob.reputation, 16)

    def test_concurrent_unique_voters(self):
        svc = StackOverflowService()
        author = svc.register_user("Author")
        q = svc.ask_question(author.user_id, "Q", "B", ["tag"])
        voters = [svc.register_user(f"V{i}") for i in range(20)]

        with ThreadPoolExecutor(max_workers=10) as pool:
            list(pool.map(lambda u: svc.vote_post(u.user_id, q.post_id, VoteType.UP), voters))
        self.assertEqual(q.vote_score, 20)


if __name__ == "__main__":
    unittest.main()
