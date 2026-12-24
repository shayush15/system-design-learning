from enums import LockerSize
from models import Package
from service import LockerService


def run_demo() -> None:
    print("=== Amazon Locker Simulation ===")
    svc = LockerService()
    svc.add_compartment("C1", LockerSize.MEDIUM)
    cid, otp = svc.deposit_package(Package("PKG-101", LockerSize.SMALL))
    print(f"Deposited into {cid} with OTP {otp}")
    pkg = svc.pickup_package(cid, otp)
    print(f"Picked up {pkg.package_id}")


if __name__ == "__main__":
    run_demo()
