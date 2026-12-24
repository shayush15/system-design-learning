from decimal import Decimal
from enums import OrderType, Side
from exchange import StockExchange
from models import Order


def run_demo() -> None:
    print("=== Online Stock Exchange Simulation ===")
    ex = StockExchange()
    ex.place_order(Order("u1", "AAPL", Side.SELL, OrderType.LIMIT, 10, Decimal("190.00")))
    trades = ex.place_order(Order("u2", "AAPL", Side.BUY, OrderType.LIMIT, 6, Decimal("192.00")))
    for t in trades:
        print(f"Trade {t.trade_id}: {t.quantity} {t.symbol} @ ${t.price}")


if __name__ == "__main__":
    run_demo()
