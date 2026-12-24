from enum import Enum


class ChannelType(Enum):
    EMAIL = "EMAIL"
    SMS = "SMS"
    PUSH = "PUSH"


class Priority(Enum):
    CRITICAL = "CRITICAL"
    NORMAL = "NORMAL"


class DeliveryStatus(Enum):
    SENT = "SENT"
    SKIPPED_OPT_OUT = "SKIPPED_OPT_OUT"
    DEDUPLICATED = "DEDUPLICATED"
    FAILED_DLQ = "FAILED_DLQ"
