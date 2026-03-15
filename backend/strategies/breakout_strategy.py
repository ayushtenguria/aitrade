from typing import Optional
from app.services.strategy.base_strategy import BaseStrategy, Signal


class BreakoutStrategy(BaseStrategy):
    """Price breakout strategy — signals when price breaks above/below recent range."""

    def __init__(self, config: dict = None):
        default_config = {"lookback_period": 20, "breakout_threshold": 0.02}
        merged = {**default_config, **(config or {})}
        super().__init__(name="Breakout", config=merged)
        self.price_history: dict[str, list[float]] = {}

    def evaluate(self, market_data: dict) -> Optional[Signal]:
        symbol = market_data.get("symbol", "")
        price = market_data.get("last_price", 0)

        if not symbol or not price:
            return None

        if symbol not in self.price_history:
            self.price_history[symbol] = []
        self.price_history[symbol].append(price)

        lookback = self.config["lookback_period"]
        if len(self.price_history[symbol]) < lookback + 1:
            return None

        self.price_history[symbol] = self.price_history[symbol][-(lookback * 3) :]

        recent = self.price_history[symbol][-lookback - 1 : -1]
        high = max(recent)
        low = min(recent)
        threshold = self.config["breakout_threshold"]

        if price > high * (1 + threshold):
            return Signal(
                action=Signal.BUY,
                symbol=symbol,
                confidence=0.65,
                reason=f"Breakout above {high:.2f} (threshold {threshold:.1%})",
            )
        elif price < low * (1 - threshold):
            return Signal(
                action=Signal.SELL,
                symbol=symbol,
                confidence=0.65,
                reason=f"Breakdown below {low:.2f} (threshold {threshold:.1%})",
            )

        return None
