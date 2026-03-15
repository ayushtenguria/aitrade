"""Dynamic strategy that executes AI-generated trading rules."""

import pandas as pd
import ta
from typing import Optional
from loguru import logger
from app.services.strategy.base_strategy import BaseStrategy, Signal


class DynamicAIStrategy(BaseStrategy):
    """Executes AI-generated buy/sell rules based on technical indicators."""

    def __init__(self, name: str, config: dict):
        super().__init__(name=name, config=config)
        self.price_history: dict[str, list[dict]] = {}  # symbol -> list of {open, high, low, close, volume}
        self.prev_indicators: dict[str, dict] = {}  # for crosses_above/below detection
        self.min_data_points = 60  # need enough for SMA50 + buffer

    def evaluate(self, market_data: dict) -> Optional[Signal]:
        symbol = market_data.get("symbol", "")
        price = market_data.get("last_price", 0)

        if not symbol or not price:
            return None

        # Accumulate OHLCV history
        if symbol not in self.price_history:
            self.price_history[symbol] = []

        self.price_history[symbol].append({
            "open": market_data.get("open", price),
            "high": market_data.get("high", price),
            "low": market_data.get("low", price),
            "close": price,
            "volume": market_data.get("volume", 0),
        })

        # Keep bounded
        self.price_history[symbol] = self.price_history[symbol][-300:]

        if len(self.price_history[symbol]) < self.min_data_points:
            return None

        # Compute all indicators
        try:
            indicators = self._compute_all_indicators(symbol)
        except Exception as e:
            logger.debug(f"Indicator computation failed for {symbol}: {e}")
            return None

        # Evaluate buy conditions
        buy_conditions = self.config.get("buy_conditions", [])
        sell_conditions = self.config.get("sell_conditions", [])
        logic = self.config.get("condition_logic", "AND")

        buy_signal = self._evaluate_conditions(buy_conditions, indicators, logic)
        sell_signal = self._evaluate_conditions(sell_conditions, indicators, logic)

        # Store current indicators for next crosses_above/below check
        prev = self.prev_indicators.get(symbol, {})
        self.prev_indicators[symbol] = indicators

        if buy_signal:
            confidence = self.config.get("confidence", 0.6)
            triggered = [c.get("description", str(c)) for c in buy_conditions]
            return Signal(
                action=Signal.BUY,
                symbol=symbol,
                confidence=confidence,
                reason=f"AI Buy: {'; '.join(triggered[:3])}",
            )
        elif sell_signal:
            confidence = self.config.get("confidence", 0.6)
            triggered = [c.get("description", str(c)) for c in sell_conditions]
            return Signal(
                action=Signal.SELL,
                symbol=symbol,
                confidence=confidence,
                reason=f"AI Sell: {'; '.join(triggered[:3])}",
            )

        return None

    def _compute_all_indicators(self, symbol: str) -> dict:
        """Compute all available indicators from price history."""
        history = self.price_history[symbol]
        df = pd.DataFrame(history)

        close = df["close"]
        high = df["high"]
        low = df["low"]
        volume = df["volume"]

        indicators = {
            "current_price": close.iloc[-1],
        }

        # Momentum
        try:
            rsi = ta.momentum.RSIIndicator(close, window=14)
            indicators["rsi"] = rsi.rsi().iloc[-1]
        except Exception:
            indicators["rsi"] = 50

        try:
            stoch = ta.momentum.StochasticOscillator(high, low, close, window=14)
            indicators["stoch_k"] = stoch.stoch().iloc[-1]
            indicators["stoch_d"] = stoch.stoch_signal().iloc[-1]
        except Exception:
            indicators["stoch_k"] = 50
            indicators["stoch_d"] = 50

        try:
            williams = ta.momentum.WilliamsRIndicator(high, low, close, lbp=14)
            indicators["williams_r"] = williams.williams_r().iloc[-1]
        except Exception:
            indicators["williams_r"] = -50

        try:
            roc = ta.momentum.ROCIndicator(close, window=12)
            indicators["roc"] = roc.roc().iloc[-1]
        except Exception:
            indicators["roc"] = 0

        # Trend
        try:
            macd = ta.trend.MACD(close)
            indicators["macd_line"] = macd.macd().iloc[-1]
            indicators["macd_signal"] = macd.macd_signal().iloc[-1]
            indicators["macd_histogram"] = macd.macd_diff().iloc[-1]
        except Exception:
            indicators["macd_line"] = 0
            indicators["macd_signal"] = 0
            indicators["macd_histogram"] = 0

        try:
            adx_ind = ta.trend.ADXIndicator(high, low, close, window=14)
            indicators["adx"] = adx_ind.adx().iloc[-1]
        except Exception:
            indicators["adx"] = 25

        try:
            indicators["sma_20"] = ta.trend.SMAIndicator(close, window=20).sma_indicator().iloc[-1]
            indicators["sma_50"] = ta.trend.SMAIndicator(close, window=50).sma_indicator().iloc[-1]
            indicators["ema_12"] = ta.trend.EMAIndicator(close, window=12).ema_indicator().iloc[-1]
            indicators["ema_26"] = ta.trend.EMAIndicator(close, window=26).ema_indicator().iloc[-1]
        except Exception:
            indicators["sma_20"] = close.iloc[-1]
            indicators["sma_50"] = close.iloc[-1]
            indicators["ema_12"] = close.iloc[-1]
            indicators["ema_26"] = close.iloc[-1]

        indicators["price_vs_sma20"] = (close.iloc[-1] / indicators["sma_20"] - 1) * 100 if indicators["sma_20"] else 0
        indicators["price_vs_sma50"] = (close.iloc[-1] / indicators["sma_50"] - 1) * 100 if indicators["sma_50"] else 0

        # Volatility
        try:
            bb = ta.volatility.BollingerBands(close, window=20)
            indicators["bb_upper"] = bb.bollinger_hband().iloc[-1]
            indicators["bb_middle"] = bb.bollinger_mavg().iloc[-1]
            indicators["bb_lower"] = bb.bollinger_lband().iloc[-1]
            indicators["bb_width"] = bb.bollinger_wband().iloc[-1]
        except Exception:
            indicators["bb_upper"] = close.iloc[-1]
            indicators["bb_middle"] = close.iloc[-1]
            indicators["bb_lower"] = close.iloc[-1]
            indicators["bb_width"] = 0

        try:
            atr_ind = ta.volatility.AverageTrueRange(high, low, close, window=14)
            indicators["atr"] = atr_ind.average_true_range().iloc[-1]
        except Exception:
            indicators["atr"] = 0

        # Volume
        vol_sma = volume.rolling(window=20).mean().iloc[-1]
        indicators["volume_ratio"] = volume.iloc[-1] / vol_sma if vol_sma > 0 else 1

        return indicators

    def _evaluate_conditions(self, conditions: list, indicators: dict, logic: str) -> bool:
        """Evaluate a list of conditions against current indicators."""
        if not conditions:
            return False

        results = []
        for cond in conditions:
            try:
                result = self._evaluate_single(cond, indicators)
                results.append(result)
            except Exception as e:
                logger.debug(f"Condition eval failed: {cond} — {e}")
                results.append(False)

        if logic == "OR":
            return any(results)
        return all(results)  # AND

    def _evaluate_single(self, condition: dict, indicators: dict) -> bool:
        """Evaluate a single condition."""
        indicator_name = condition.get("indicator", "")
        operator = condition.get("operator", "")
        value = condition.get("value")

        if indicator_name not in indicators:
            return False

        current_val = float(indicators[indicator_name])

        # Value can be a number or another indicator name
        if isinstance(value, str) and value in indicators:
            compare_val = float(indicators[value])
        else:
            compare_val = float(value)

        if operator == "<":
            return current_val < compare_val
        elif operator == ">":
            return current_val > compare_val
        elif operator == "<=":
            return current_val <= compare_val
        elif operator == ">=":
            return current_val >= compare_val
        elif operator == "==":
            return abs(current_val - compare_val) < 0.01
        elif operator == "crosses_above":
            # Need previous value
            prev = self.prev_indicators.get(indicator_name, {})
            prev_val = prev.get(indicator_name, current_val)
            if isinstance(value, str) and value in indicators:
                prev_compare = prev.get(value, compare_val)
                return prev_val <= prev_compare and current_val > compare_val
            return prev_val <= compare_val and current_val > compare_val
        elif operator == "crosses_below":
            prev = self.prev_indicators.get(indicator_name, {})
            prev_val = prev.get(indicator_name, current_val)
            if isinstance(value, str) and value in indicators:
                prev_compare = prev.get(value, compare_val)
                return prev_val >= prev_compare and current_val < compare_val
            return prev_val >= compare_val and current_val < compare_val

        return False

    def preload_history(self, symbol: str, history: list[dict]):
        """Pre-load historical candles so the strategy can produce signals immediately."""
        self.price_history[symbol] = history[-300:]
        logger.info(f"Pre-loaded {len(self.price_history[symbol])} candles for {symbol}")
