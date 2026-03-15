import pandas as pd
import ta
from typing import Optional
from app.services.strategy.base_strategy import BaseStrategy, Signal


class RSIStrategy(BaseStrategy):
    """RSI-based mean reversion strategy."""

    def __init__(self, config: dict = None):
        default_config = {
            "rsi_period": 14,
            "oversold": 30,
            "overbought": 70,
        }
        merged = {**default_config, **(config or {})}
        super().__init__(name="RSI Strategy", config=merged)
        self.price_history: dict[str, list[float]] = {}

    def evaluate(self, market_data: dict) -> Optional[Signal]:
        symbol = market_data.get("symbol", "")
        price = market_data.get("last_price", 0)

        if not symbol or not price:
            return None

        # Accumulate price history
        if symbol not in self.price_history:
            self.price_history[symbol] = []
        self.price_history[symbol].append(price)

        # Need enough data for RSI
        period = self.config["rsi_period"]
        if len(self.price_history[symbol]) < period + 1:
            return None

        # Keep only recent data
        self.price_history[symbol] = self.price_history[symbol][-(period * 3) :]

        # Calculate RSI
        series = pd.Series(self.price_history[symbol])
        rsi_indicator = ta.momentum.RSIIndicator(series, window=period)
        rsi = rsi_indicator.rsi().iloc[-1]

        if rsi < self.config["oversold"]:
            return Signal(
                action=Signal.BUY,
                symbol=symbol,
                confidence=min((self.config["oversold"] - rsi) / self.config["oversold"], 1.0),
                reason=f"RSI oversold at {rsi:.1f}",
            )
        elif rsi > self.config["overbought"]:
            return Signal(
                action=Signal.SELL,
                symbol=symbol,
                confidence=min(
                    (rsi - self.config["overbought"]) / (100 - self.config["overbought"]), 1.0
                ),
                reason=f"RSI overbought at {rsi:.1f}",
            )

        return Signal(action=Signal.HOLD, symbol=symbol, reason=f"RSI neutral at {rsi:.1f}")
