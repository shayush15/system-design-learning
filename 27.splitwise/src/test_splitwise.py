import unittest
from decimal import Decimal
from service import SplitwiseService
from splits import EqualSplitStrategy, ExactSplitStrategy, PercentSplitStrategy


class TestSplitwise(unittest.TestCase):
    def test_penny_exact_equal_percent_and_simplify(self):
        svc = SplitwiseService()
        a = svc.register_user("Alice")
        b = svc.register_user("Bob")
        c = svc.register_user("Carol")
        svc.create_group("g1", [a.user_id, b.user_id, c.user_id])

        e1 = svc.add_expense("g1", "Pizza", a.user_id, Decimal("10.00"), EqualSplitStrategy(), [a.user_id, b.user_id, c.user_id])
        self.assertEqual(sum(e1.splits.values()), Decimal("10.00"))

        e2 = svc.add_expense("g1", "Drinks", b.user_id, Decimal("20.00"), PercentSplitStrategy(), [a.user_id, b.user_id], [Decimal("50"), Decimal("50")])
        self.assertEqual(sum(e2.splits.values()), Decimal("20.00"))

        settlements = svc.simplify_debts("g1")
        # Net balances sum to 0; simplified payments settle all debts cleanly
        self.assertTrue(len(settlements) <= 2)
        self.assertEqual(sum(s.amount for s in settlements), Decimal("6.67"))

    def test_exact_split_validation(self):
        with self.assertRaises(ValueError):
            ExactSplitStrategy().compute(Decimal("10.00"), ["a", "b"], [Decimal("4.00"), Decimal("4.00")])


if __name__ == "__main__":
    unittest.main()
