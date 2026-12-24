from dataclasses import dataclass
from datetime import datetime
from enums import LockerSize


@dataclass(frozen=True)
class Package:
    package_id: str
    size: LockerSize


@dataclass
class Compartment:
    compartment_id: str
    size: LockerSize
    is_free: bool = True
    package: Package | None = None
    otp: str | None = None
    expires_at: datetime | None = None
    failed_attempts: int = 0
