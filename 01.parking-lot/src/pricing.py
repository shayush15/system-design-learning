import math
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from decimal import Decimal
from enums import VehicleType
from models_ticket_payment import ParkingTicket


class PricingStrategy(ABC):
    @abstractmethod
    def calculate_fee(self, ticket: ParkingTicket) -> Decimal:
        pass


def _elapsed_seconds(ticket: ParkingTicket) -> float:
    end = ticket.exit_time or datetime.now(timezone.utc)
    return max(0.0, (end - ticket.entry_time).total_seconds())


class HourlyPricingStrategy(PricingStrategy):
    """Charges per started hour, tiered by vehicle type (minimum 1 hour)."""

    DEFAULT_RATES: dict[VehicleType, Decimal] = {
        VehicleType.MOTORCYCLE: Decimal("2.00"),
        VehicleType.CAR: Decimal("5.00"),
        VehicleType.ELECTRIC_CAR: Decimal("6.00"),
        VehicleType.VAN: Decimal("8.00"),
        VehicleType.TRUCK: Decimal("12.00"),
    }

    def __init__(self, rates: dict[VehicleType, Decimal] | None = None):
        self._rates = rates or self.DEFAULT_RATES

    def calculate_fee(self, ticket: ParkingTicket) -> Decimal:
        hours = max(1, math.ceil(_elapsed_seconds(ticket) / 3600))
        rate = self._rates[ticket.vehicle.vehicle_type]
        return (rate * Decimal(hours)).quantize(Decimal("0.01"))


class DailyPricingStrategy(PricingStrategy):
    """Charges per started 24-hour day (minimum 1 full day)."""

    def __init__(self, daily_rate: Decimal = Decimal("40.00")):
        self._daily_rate = daily_rate

    def calculate_fee(self, ticket: ParkingTicket) -> Decimal:
        days = max(1, math.ceil(_elapsed_seconds(ticket) / 86400))
        return (self._daily_rate * Decimal(days)).quantize(Decimal("0.01"))


class PeakHourPricingDecorator(PricingStrategy):
    """Decorator Pattern: applies a surge multiplier to any wrapped PricingStrategy."""

    def __init__(self, wrapped: PricingStrategy, multiplier: Decimal = Decimal("1.50")):
        if multiplier < Decimal("1.0"):
            raise ValueError("multiplier must be >= 1.0")
        self._wrapped = wrapped
        self._multiplier = multiplier

    def calculate_fee(self, ticket: ParkingTicket) -> Decimal:
        base_fee = self._wrapped.calculate_fee(ticket)
        return (base_fee * self._multiplier).quantize(Decimal("0.01"))


class LostTicketPricingStrategy(PricingStrategy):
    def __init__(self, flat_penalty: Decimal = Decimal("50.00")):
        self._flat_penalty = flat_penalty

    def calculate_fee(self, ticket: ParkingTicket) -> Decimal:
        return self._flat_penalty.quantize(Decimal("0.01"))
