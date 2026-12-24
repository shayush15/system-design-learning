from enum import Enum


class PaymentStatus(Enum):
    PROCESSING = "PROCESSING"
    CAPTURED = "CAPTURED"
    FAILED = "FAILED"
    REFUNDED = "REFUNDED"


class LedgerDirection(Enum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"
