from enum import Enum


class ReceiptStatus(Enum):
    SENT = "SENT"
    DELIVERED = "DELIVERED"
    READ = "READ"


class PresenceStatus(Enum):
    ONLINE = "ONLINE"
    OFFLINE = "OFFLINE"
