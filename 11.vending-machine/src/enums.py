from decimal import Decimal
from enum import Enum


class MachineStateType(str, Enum):
    IDLE = "IDLE"
    HAS_MONEY = "HAS_MONEY"
    DISPENSING = "DISPENSING"
    OUT_OF_STOCK = "OUT_OF_STOCK"


class Denomination(Enum):
    ONE = Decimal("1")
    FIVE = Decimal("5")
    TEN = Decimal("10")
    TWENTY = Decimal("20")
    FIFTY = Decimal("50")
    HUNDRED = Decimal("100")


class VendingError(Exception):
    """Base exception for vending machine domain errors."""


class InvalidStateError(VendingError):
    """Raised when an action is invalid in the current machine state."""


class InvalidRackError(VendingError):
    """Raised when a rack code does not exist."""


class OutOfStockError(VendingError):
    """Raised when the selected rack or entire machine is out of stock."""


class InsufficientFundsError(VendingError):
    """Raised when inserted money is less than product price."""


class InsufficientChangeError(VendingError):
    """Raised when the machine cannot return exact change."""
