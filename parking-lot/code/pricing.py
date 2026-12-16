from abc import ABC, abstractmethod
from datetime import datetime

class PricingStrategy(ABC):
    @abstractmethod
    def calculate_fee(self, ticket):
        pass

class HourlyPricingStrategy(PricingStrategy):
    def calculate_fee(self, ticket):
        duration_hours = (datetime.now() - ticket.entry_time).total_seconds() / 3600
        rate_per_hour = 10.0
        return max(1.0, duration_hours * rate_per_hour)

class DailyPricingStrategy(PricingStrategy):
    def calculate_fee(self, ticket):
        duration_days = (datetime.now() - ticket.entry_time).total_seconds() / (3600 * 24)
        daily_rate = 200.0
        return max(1.0, duration_days * daily_rate)
