import unittest
from vcs import Repository


class TestVCS(unittest.TestCase):
    def test_branch_commit_checkout_isolation(self):
        repo = Repository()
        repo.add("a.txt", "hello")
        c1 = repo.commit("c1")

        repo.create_branch("feat")
        repo.checkout("feat")
        repo.add("a.txt", "hello feat")
        c2 = repo.commit("c2")

        self.assertEqual([c.commit_id for c in repo.log()], [c2.commit_id, c1.commit_id])
        repo.checkout("main")
        self.assertEqual(repo.read_file("a.txt"), "hello")
        self.assertEqual([c.commit_id for c in repo.log()], [c1.commit_id])


if __name__ == "__main__":
    unittest.main()
