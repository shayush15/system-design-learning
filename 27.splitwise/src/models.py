import uuid
from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class User:
    name: str
    user_id: str = field(default_factory=lambda: f"usr_{uuid.uuid4().hex[:8]}")


@dataclass(frozen=True)
class Expense:
    group_id: str
    description: str
    paid_by: str
    amount: Decimal
    splits: dict[str, Decimal]
    expense_id: str = field(default_factory=lambda: f"exp_{uuid.uuid4().hex[:8]}")


@dataclass(frozen=True)
class Settlement:
    from_user: str
    to_user: str
    amount: Decimal
