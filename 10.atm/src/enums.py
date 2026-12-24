from enum import Enum


class ATMStateType(str, Enum):
    IDLE = "IDLE"
    CARD_INSERTED = "CARD_INSERTED"
    PIN_VERIFIED = "PIN_VERIFIED"
    DISPENSING = "DISPENSING"
    OUT_OF_SERVICE = "OUT_OF_SERVICE"


class TransactionType(str, Enum):
    DEBIT = "DEBIT"
    REVERSAL = "REVERSAL"


class TransactionStatus(str, Enum):
    AUTHORIZED = "AUTHORIZED"
    COMPLETED = "COMPLETED"
    REVERSED = "REVERSED"


class Denomination(int, Enum):
    TWO_THOUSAND = 2000
    FIVE_HUNDRED = 500
    ONE_HUNDRED = 100


class ATMError(Exception):
    """Base domain exception for ATM operations."""


class InvalidStateError(ATMError):
    """Raised when an operation is invalid for the current ATM state."""


class CardNotFoundError(ATMError):
    """Raised when card number is unrecognized."""


class CardLockedError(ATMError):
    """Raised when card is locked due to excessive failed PIN attempts."""


class InvalidPinError(ATMError):
    """Raised when entered PIN does not match."""


class InsufficientFundsError(ATMError):
    """Raised when account balance is below requested withdrawal."""


class InsufficientCashError(ATMError):
    """Raised when ATM cassettes cannot fulfill the requested denominations."""


class DispenserJamError(ATMError):
    """Raised when physical cash dispenser jams during dispensing."""
