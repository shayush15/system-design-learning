from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict

from enums import IngredientType


@dataclass(frozen=True)
class LowIngredientAlert:
    ingredient: IngredientType
    remaining: int
    threshold: int
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class BrewReceipt:
    description: str
    total_cost: Decimal
    paid_amount: Decimal
    change_returned: Decimal
    ingredients_used: Dict[IngredientType, int]
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
