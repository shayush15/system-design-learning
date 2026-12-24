from abc import ABC, abstractmethod
from decimal import Decimal


class PSPAdapter(ABC):
    @abstractmethod
    def execute_charge(self, amount: Decimal, currency: str, idempotency_key: str) -> bool:
        pass

    @abstractmethod
    def execute_refund(self, tx_id: str, amount: Decimal) -> bool:
        pass


class MockPSPAdapter(PSPAdapter):
    def __init__(self, should_succeed: bool = True):
        self.should_succeed = should_succeed
        self.charge_calls = 0

    def execute_charge(self, amount: Decimal, currency: str, idempotency_key: str) -> bool:
        self.charge_calls += 1
        return self.should_succeed

    def execute_refund(self, tx_id: str, amount: Decimal) -> bool:
        return self.should_succeed
