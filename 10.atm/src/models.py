from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict

from enums import Denomination, TransactionStatus, TransactionType


@dataclass(frozen=True)
class Account:
    account_id: str
    owner_name: str
    balance: Decimal
    currency: str = "INR"


@dataclass
class MutableAccount:
    account_id: str
    owner_name: str
    balance: Decimal
    currency: str = "INR"

    def snapshot(self) -> Account:
        return Account(
            account_id=self.account_id,
            owner_name=self.owner_name,
            balance=self.balance,
            currency=self.currency,
        )


@dataclass
class Card:
    card_number: str
    account_id: str
    pin: str
    failed_attempts: int = 0
    is_locked: bool = False


@dataclass(frozen=True)
class LedgerEntry:
    transaction_id: str
    idempotency_key: str
    account_id: str
    atm_id: str
    txn_type: TransactionType
    amount: Decimal
    status: TransactionStatus
    balance_after: Decimal
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class ATMReceipt:
    transaction_id: str
    atm_id: str
    card_number: str
    amount: Decimal
    dispensed_notes: Dict[Denomination, int]
    balance_after: Decimal
    status: TransactionStatus
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
