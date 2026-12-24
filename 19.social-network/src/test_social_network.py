import unittest
from enums import PostVisibility
from service import SocialNetworkService


class TestSocialNetwork(unittest.TestCase):
    def test_follow_privacy_and_block_filtering(self):
        svc = SocialNetworkService()
        alice = svc.register_user("Alice")
        bob = svc.register_user("Bob")
        svc.follow(bob.user_id, alice.user_id)

        p1 = svc.create_post(alice.user_id, "Followers-only update", PostVisibility.FOLLOWERS_ONLY)
        self.assertEqual([p.post_id for p in svc.get_news_feed(bob.user_id)], [p1.post_id])

        svc.block_user(alice.user_id, bob.user_id)
        self.assertEqual(svc.get_news_feed(bob.user_id), [])
        with self.assertRaises(PermissionError):
            svc.follow(bob.user_id, alice.user_id)


if __name__ == "__main__":
    unittest.main()
