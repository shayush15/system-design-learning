import threading
import uuid
from decimal import Decimal
from typing import Dict, List, Optional

from enums import (
    CardLockedError,
    CardNotFoundError,
    InsufficientFundsError,
    InvalidPinError,
    TransactionStatus,
    TransactionType,
)
from models import Account, Card, LedgerEntry, MutableAccount


class BankGateway:
    """Thread-safe Core Banking Ledger with PIN lockout and idempotent transactions."""

    MAX_PIN_ATTEMPTS = 3

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._accounts: Dict[str, MutableAccount] = {}
        self._cards: Dict[str, Card] = {}
        self._ledger: List[LedgerEntry] = []
        self._idempotency_map: Dict[str, LedgerEntry] = {}

    def register_account(
        self, account_id: str, owner_name: str, initial_balance: Decimal
    ) -> Account:
        with self._lock:
            acc = MutableAccount(
                account_id=account_id,
                owner_name=owner_name,
                balance=initial_balance,
            )
            self._accounts[account_id] = acc
            return acc.snapshot()

    def register_card(self, card_number: str, account_id: str, pin: str) -> None:
        with self._lock:
            if account_id not in self._accounts:
                raise ValueError(f"Unknown account {account_id}")
            self._cards[card_number] = Card(
                card_number=card_number,
                account_id=account_id,
                pin=pin,
            )

    def validate_card(self, card_number: str) -> Card:
        with self._lock:
            card = self._cards.get(card_number)
            if card is None:
                raise CardNotFoundError(f"Card {card_number} not found.")
            if card.is_locked:
                raise CardLockedError(f"Card {card_number} is locked.")
            return card

    def verify_pin(self, card_number: str, pin: str) -> bool:
        with self._lock:
            card = self._cards.get(card_number)
            if card is None:
                raise CardNotFoundError(f"Card {card_number} not found.")
            if card.is_locked:
                raise CardLockedError(f"Card {card_number} is locked.")
            if card.pin != pin:
                card.failed_attempts += 1
                if card.failed_attempts >= self.MAX_PIN_ATTEMPTS:
                    card.is_locked = True
                    raise CardLockedError(
                        f"Card {card_number} locked after {self.MAX_PIN_ATTEMPTS} invalid PINs."
                    )
                remaining = self.MAX_PIN_ATTEMPTS - card.failed_attempts
                raise InvalidPinError(
                    f"Invalid PIN. {remaining} attempt(s) remaining."
                )
            card.failed_attempts = 0
            return True

    def get_balance(self, card_number: str) -> Decimal:
        with self._lock:
            card = self._cards.get(card_number)
            if card is None:
                raise CardNotFoundError(f"Card {card_number} not found.")
            return self._accounts[card.account_id].balance

    def authorize_debit(
        self,
        card_number: str,
        atm_id: str,
        amount: Decimal,
        idempotency_key: str,
    ) -> LedgerEntry:
        with self._lock:
            existing = self._idempotency_map.get(idempotency_key)
            if existing is not None:
                return existing

            card = self._cards.get(card_number)
            if card is None:
                raise CardNotFoundError(f"Card {card_number} not found.")
            if card.is_locked:
                raise CardLockedError(f"Card {card_number} is locked.")

            account = self._accounts[card.account_id]
            if account.balance < amount:
                raise InsufficientFundsError(
                    f"Insufficient balance: {account.balance} < {amount}"
                )

            account.balance -= amount
            entry = LedgerEntry(
                transaction_id=f"txn_{uuid.uuid4().hex[:12]}",
                idempotency_key=idempotency_key,
                account_id=account.account_id,
                atm_id=atm_id,
                txn_type=TransactionType.DEBIT,
                amount=amount,
                status=TransactionStatus.AUTHORIZED,
                balance_after=account.balance,
            )
            self._ledger.append(entry)
            self._idempotency_map[idempotency_key] = entry
            return entry

    def confirm_debit(self, transaction_id: str) -> LedgerEntry:
        with self._lock:
            for idx, entry in enumerate(self._ledger):
                if entry.transaction_id == transaction_id:
                    updated = LedgerEntry(
                        transaction_id=entry.transaction_id,
                        idempotency_key=entry.idempotency_key,
                        account_id=entry.account_id,
                        atm_id=entry.atm_id,
                        txn_type=entry.txn_type,
                        amount=entry.amount,
                        status=TransactionStatus.COMPLETED,
                        balance_after=entry.balance_after,
                        created_at=entry.created_at,
                    )
                    self._ledger[idx] = updated
                    self._idempotency_map[entry.idempotency_key] = updated
                    return updated
            raise ValueError(f"Transaction {transaction_id} not found.")

    def reverse_debit(
        self, original_txn: LedgerEntry, reversal_idempotency_key: str
    ) -> LedgerEntry:
        with self._lock:
            existing = self._idempotency_map.get(reversal_idempotency_key)
            if existing is not None:
                return existing

            account = self._accounts[original_txn.account_id]
            account.balance += original_txn.amount

            # Mark original entry reversed
            for idx, entry in enumerate(self._ledger):
                if entry.transaction_id == original_txn.transaction_id:
                    self._ledger[idx] = LedgerEntry(
                        transaction_id=entry.transaction_id,
                        idempotency_key=entry.idempotency_key,
                        account_id=entry.account_id,
                        atm_id=entry.atm_id,
                        txn_type=entry.txn_type,
                        amount=entry.amount,
                        status=TransactionStatus.REVERSED,
                        balance_after=entry.balance_after,
                        created_at=entry.created_at,
                    )
                    break

            reversal = LedgerEntry(
                transaction_id=f"rev_{uuid.uuid4().hex[:12]}",
                idempotency_key=reversal_idempotency_key,
                account_id=account.account_id,
                atm_id=original_txn.atm_id,
                txn_type=TransactionType.REVERSAL,
                amount=original_txn.amount,
                status=TransactionStatus.COMPLETED,
                balance_after=account.balance,
            )
            self._ledger.append(reversal)
            self._idempotency_map[reversal_idempotency_key] = reversal
            return reversal

    def get_ledger(self, account_id: Optional[str] = None) -> List[LedgerEntry]:
        with self._lock:
            if account_id is None:
                return list(self._ledger)
            return [e for e in self._ledger if e.account_id == account_id]
