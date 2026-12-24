from decimal import Decimal
from service import SplitwiseService
from splits import EqualSplitStrategy, ExactSplitStrategy


def run_demo() -> None:
    print("=== Splitwise Simulation ===")
    svc = SplitwiseService()
    a = svc.register_user("Alice")
    b = svc.register_user("Bob")
    c = svc.register_user("Carol")
    svc.create_group("trip", [a.user_id, b.user_id, c.user_id])

    svc.add_expense("trip", "Dinner", a.user_id, Decimal("100.00"), EqualSplitStrategy(), [a.user_id, b.user_id, c.user_id])
    svc.add_expense("trip", "Cab", b.user_id, Decimal("30.00"), ExactSplitStrategy(), [a.user_id, c.user_id], [Decimal("15"), Decimal("15")])

    for s in svc.simplify_debts("trip"):
        print(f"{s.from_user} pays {s.to_user}: ${s.amount}")


if __name__ == "__main__":
    run_demo()
