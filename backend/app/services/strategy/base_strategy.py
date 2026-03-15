from abc import ABC, abstractmethod
from typing import Optional
from loguru import logger


class Signal:
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"

    def __init__(self, action: str, symbol: str, confidence: float = 0.0, reason: str = ""):
        self.action = action
        self.symbol = symbol
        self.confidence = confidence
        self.reason = reason

    def to_dict(self) -> dict:
        return {
            "action": self.action,
            "symbol": self.symbol,
            "confidence": self.confidence,
            "reason": self.reason,
        }


class BaseStrategy(ABC):
    def __init__(self, name: str, config: dict = None):
        self.name = name
        self.config = config or {}
        self.is_active = False

    @abstractmethod
    def evaluate(self, market_data: dict) -> Optional[Signal]:
        """Evaluate market data and return a trading signal."""
        pass

    def start(self):
        self.is_active = True
        logger.info(f"Strategy '{self.name}' started")

    def stop(self):
        self.is_active = False
        logger.info(f"Strategy '{self.name}' stopped")
