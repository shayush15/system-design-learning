import heapq
import threading
from collections import defaultdict
from decimal import Decimal
from models import Expense, Settlement, User
from splits import SplitStrategy


class SplitwiseService:
    def __init__(self):
        self._lock = threading.Lock()
        self._users: dict[str, User] = {}
        self._groups: dict[str, set[str]] = {}
        self._expenses: list[Expense] = []
        # group_id -> user_id -> net balance (+ means owed money, - means owes money)
        self._net_balances: dict[str, dict[str, Decimal]] = defaultdict(lambda: defaultdict(Decimal))

    def register_user(self, name: str) -> User:
        u = User(name=name)
        with self._lock:
            self._users[u.user_id] = u
        return u

    def create_group(self, group_id: str, member_ids: list[str]) -> None:
        with self._lock:
            self._groups[group_id] = set(member_ids)

    def add_expense(
        self,
        group_id: str,
        description: str,
        paid_by: str,
        amount: Decimal,
        strategy: SplitStrategy,
        participants: list[str],
        values: list[Decimal] | None = None,
    ) -> Expense:
        if amount <= Decimal("0"):
            raise ValueError("Expense amount must be positive")
        splits = strategy.compute(amount, participants, values)
        exp = Expense(group_id=group_id, description=description, paid_by=paid_by, amount=amount, splits=splits)
        with self._lock:
            members = self._groups[group_id]
            if paid_by not in members or any(p not in members for p in participants):
                raise ValueError("All users must belong to the group")
            self._expenses.append(exp)
            bal = self._net_balances[group_id]
            bal[paid_by] += amount.quantize(Decimal("0.01"))
            for uid, share in splits.items():
                bal[uid] -= share
        return exp

    def simplify_debts(self, group_id: str) -> list[Settlement]:
        with self._lock:
            bal = dict(self._net_balances.get(group_id, {}))

        creditors: list[tuple[Decimal, str]] = []  # max-heap via negated amount
        debtors: list[tuple[Decimal, str]] = []
        for uid, net in bal.items():
            if net > Decimal("0.00"):
                heapq.heappush(creditors, (-net, uid))
            elif net < Decimal("0.00"):
                heapq.heappush(debtors, (net, uid))  # already negative

        settlements: list[Settlement] = []
        while creditors and debtors:
            neg_cred, cred_id = heapq.heappop(creditors)
            debt_neg, debt_id = heapq.heappop(debtors)
            cred_amt = -neg_cred
            debt_amt = -debt_neg
            transfer = min(cred_amt, debt_amt).quantize(Decimal("0.01"))
            settlements.append(Settlement(from_user=debt_id, to_user=cred_id, amount=transfer))
            if cred_amt > transfer:
                heapq.heappush(creditors, (-(cred_amt - transfer), cred_id))
            if debt_amt > transfer:
                heapq.heappush(debtors, (-(debt_amt - transfer), debt_id))
        return settlements
