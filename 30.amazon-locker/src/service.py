import secrets
import threading
from datetime import datetime, timedelta, timezone
from enums import LockerSize
from models import Compartment, Package


class LockerService:
    def __init__(self, hold_hours: int = 72):
        self._lock = threading.Lock()
        self._compartments: dict[str, Compartment] = {}
        self._hold_hours = hold_hours

    def add_compartment(self, compartment_id: str, size: LockerSize) -> None:
        with self._lock:
            self._compartments[compartment_id] = Compartment(compartment_id, size)

    def deposit_package(self, pkg: Package, now: datetime | None = None) -> tuple[str, str]:
        ts = now or datetime.now(timezone.utc)
        with self._lock:
            candidates = sorted(
                (c for c in self._compartments.values() if c.is_free and c.size.value >= pkg.size.value),
                key=lambda c: c.size.value,
            )
            if not candidates:
                raise RuntimeError("No compatible free locker compartment")
            comp = candidates[0]
            otp = f"{secrets.randbelow(1_000_000):06d}"
            comp.is_free = False
            comp.package = pkg
            comp.otp = otp
            comp.expires_at = ts + timedelta(hours=self._hold_hours)
            comp.failed_attempts = 0
            return comp.compartment_id, otp

    def pickup_package(self, compartment_id: str, otp: str, now: datetime | None = None) -> Package:
        ts = now or datetime.now(timezone.utc)
        with self._lock:
            comp = self._compartments[compartment_id]
            if comp.is_free or not comp.package:
                raise ValueError("Compartment is empty")
            if comp.expires_at and ts > comp.expires_at:
                raise TimeoutError("Pickup window expired")
            if comp.failed_attempts >= 5:
                raise PermissionError("Compartment locked after too many failed OTP attempts")
            if comp.otp != otp:
                comp.failed_attempts += 1
                raise ValueError("Invalid OTP")
            pkg = comp.package
            comp.is_free = True
            comp.package = None
            comp.otp = None
            comp.expires_at = None
            comp.failed_attempts = 0
            return pkg

    def expire_unclaimed(self, now: datetime | None = None) -> list[str]:
        ts = now or datetime.now(timezone.utc)
        expired_pkgs: list[str] = []
        with self._lock:
            for comp in self._compartments.values():
                if not comp.is_free and comp.expires_at and ts > comp.expires_at and comp.package:
                    expired_pkgs.append(comp.package.package_id)
                    comp.is_free = True
                    comp.package = None
                    comp.otp = None
                    comp.expires_at = None
        return expired_pkgs
