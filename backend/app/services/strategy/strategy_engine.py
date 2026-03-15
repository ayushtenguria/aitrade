from typing import Optional
from loguru import logger
from app.services.strategy.base_strategy import BaseStrategy, Signal


class StrategyEngine:
    """Manages and runs trading strategies."""

    def __init__(self):
        self.strategies: dict[str, BaseStrategy] = {}
        self.is_running = False

    def register_strategy(self, strategy: BaseStrategy):
        self.strategies[strategy.name] = strategy
        logger.info(f"Strategy registered: {strategy.name}")

    def unregister_strategy(self, name: str):
        if name in self.strategies:
            self.strategies[name].stop()
            del self.strategies[name]
            logger.info(f"Strategy unregistered: {name}")

    def start_strategy(self, name: str):
        if name in self.strategies:
            self.strategies[name].start()

    def stop_strategy(self, name: str):
        if name in self.strategies:
            self.strategies[name].stop()

    def evaluate_all(self, market_data: dict) -> list[Signal]:
        """Run all active strategies against market data."""
        signals = []
        for name, strategy in self.strategies.items():
            if not strategy.is_active:
                continue
            try:
                signal = strategy.evaluate(market_data)
                if signal and signal.action != Signal.HOLD:
                    signals.append(signal)
                    logger.info(
                        f"Signal from {name}: {signal.action} {signal.symbol} "
                        f"(confidence: {signal.confidence:.1%})"
                    )
            except Exception as e:
                logger.error(f"Error in strategy {name}: {e}")
        return signals

    def get_active_strategies(self) -> list[str]:
        return [name for name, s in self.strategies.items() if s.is_active]

    def get_all_strategies(self) -> dict:
        return {
            name: {
                "name": name,
                "active": s.is_active,
                "config": s.config,
            }
            for name, s in self.strategies.items()
        }

    def start(self):
        self.is_running = True
        logger.info("Strategy Engine started")

    def stop(self):
        self.is_running = False
        for strategy in self.strategies.values():
            strategy.stop()
        logger.info("Strategy Engine stopped")


# Singleton
strategy_engine = StrategyEngine()
