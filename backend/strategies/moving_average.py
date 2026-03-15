import pandas as pd
from typing import Optional
from app.services.strategy.base_strategy import BaseStrategy, Signal


class MovingAverageCrossover(BaseStrategy):
    """SMA crossover strategy — buy when fast crosses above slow, sell on opposite."""

    def __init__(self, config: dict = None):
        default_config = {"fast_period": 10, "slow_period": 30}
        merged = {**default_config, **(config or {})}
        super().__init__(name="MA Crossover", config=merged)
        self.price_history: dict[str, list[float]] = {}
        self.prev_signal: dict[str, str] = {}

    def evaluate(self, market_data: dict) -> Optional[Signal]:
        symbol = market_data.get("symbol", "")
        price = market_data.get("last_price", 0)

        if not symbol or not price:
            return None

        if symbol not in self.price_history:
            self.price_history[symbol] = []
        self.price_history[symbol].append(price)

        slow = self.config["slow_period"]
        if len(self.price_history[symbol]) < slow + 1:
            return None

        self.price_history[symbol] = self.price_history[symbol][-(slow * 3) :]

        series = pd.Series(self.price_history[symbol])
        fast_ma = series.rolling(self.config["fast_period"]).mean().iloc[-1]
        slow_ma = series.rolling(slow).mean().iloc[-1]

        current = "above" if fast_ma > slow_ma else "below"
        prev = self.prev_signal.get(symbol)
        self.prev_signal[symbol] = current

        if prev == "below" and current == "above":
            return Signal(
                action=Signal.BUY,
                symbol=symbol,
                confidence=0.6,
                reason=f"Fast MA ({fast_ma:.2f}) crossed above Slow MA ({slow_ma:.2f})",
            )
        elif prev == "above" and current == "below":
            return Signal(
                action=Signal.SELL,
                symbol=symbol,
                confidence=0.6,
                reason=f"Fast MA ({fast_ma:.2f}) crossed below Slow MA ({slow_ma:.2f})",
            )

        return None
