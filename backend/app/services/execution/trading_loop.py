"""Auto-trading loop: connects market data → strategy evaluation → trade execution."""

import asyncio
from datetime import datetime
from loguru import logger
from sqlalchemy import select

from app.core.database import async_session
from app.core.config import get_settings
from app.services.market.market_data import market_engine
from app.services.strategy.strategy_engine import strategy_engine
from app.services.execution.executor import execution_engine
from app.services.risk.risk_manager import risk_manager


class TradingLoop:
    """Orchestrates the full auto-trading pipeline."""

    def __init__(self):
        self.is_running = False
        self._task: asyncio.Task | None = None
        self.trade_log: list[dict] = []  # in-memory log for quick access
        self.signals_log: list[dict] = []

    async def start(self):
        """Start the auto-trading loop."""
        if self.is_running:
            logger.warning("Trading loop already running")
            return

        self.is_running = True

        # Subscribe to market data ticks
        market_engine.subscribe(self._on_tick)

        # Also start a periodic evaluation loop for polled data
        self._task = asyncio.create_task(self._evaluation_loop())
        logger.info("Trading loop started")

    async def stop(self):
        """Stop the trading loop."""
        self.is_running = False
        market_engine.unsubscribe(self._on_tick)
        if self._task:
            self._task.cancel()
            self._task = None
        logger.info("Trading loop stopped")

    async def _on_tick(self, tick_data: dict):
        """Called on every market tick — evaluate strategies and execute signals."""
        if not self.is_running:
            return
        await self._process_tick(tick_data)

    async def _evaluation_loop(self):
        """Periodically evaluate all strategies against latest market data."""
        while self.is_running:
            try:
                ticks = await market_engine.get_all_ticks()
                for symbol, tick_data in ticks.items():
                    await self._process_tick(tick_data)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Evaluation loop error: {e}")

            await asyncio.sleep(15)  # evaluate every 15 seconds

    async def _process_tick(self, tick_data: dict):
        """Process a single tick through strategy engine and execute signals."""
        if not strategy_engine.is_running:
            return

        symbol = tick_data.get("symbol", "")
        price = tick_data.get("last_price", 0)
        if not symbol or not price:
            return

        # Evaluate all active strategies
        signals = strategy_engine.evaluate_all(tick_data)

        for signal in signals:
            # Log the signal
            signal_entry = {
                "timestamp": datetime.now().isoformat(),
                "symbol": signal.symbol,
                "action": signal.action,
                "confidence": signal.confidence,
                "reason": signal.reason,
                "price": price,
            }
            self.signals_log.append(signal_entry)
            self.signals_log = self.signals_log[-100:]  # keep last 100

            # Execute the trade
            try:
                # Dynamic position sizing based on stock price and capital
                settings = get_settings()
                capital = 100000.0  # mock capital
                risk_pct = settings.max_risk_per_trade_percent / 100
                quantity = max(1, int((capital * risk_pct) / price))

                async with async_session() as db:
                    result = await execution_engine.execute_signal(
                        db=db,
                        symbol=signal.symbol,
                        side=signal.action,
                        quantity=quantity,
                        price=price,
                        strategy_name=f"AI: {signal.reason[:50]}",
                    )

                    trade_entry = {
                        "timestamp": datetime.now().isoformat(),
                        "symbol": signal.symbol,
                        "side": signal.action,
                        "quantity": quantity,
                        "price": price,
                        "status": result.get("status", "unknown"),
                        "reason": signal.reason,
                        "mode": execution_engine.mode,
                        "confidence": signal.confidence,
                    }

                    if result.get("status") == "executed":
                        logger.info(
                            f"[TRADE] {signal.action} {signal.symbol} @ {price} "
                            f"({execution_engine.mode}) — {signal.reason}"
                        )
                        trade_entry["trade_id"] = result.get("trade_id")
                    elif result.get("status") == "blocked":
                        logger.warning(f"[BLOCKED] {signal.symbol}: {result.get('reason')}")
                        trade_entry["block_reason"] = result.get("reason")

                    self.trade_log.append(trade_entry)
                    self.trade_log = self.trade_log[-200:]  # keep last 200

            except Exception as e:
                logger.error(f"Trade execution error for {signal.symbol}: {e}")

    def get_trade_log(self) -> list[dict]:
        return list(reversed(self.trade_log))

    def get_signals_log(self) -> list[dict]:
        return list(reversed(self.signals_log))

    def get_stats(self) -> dict:
        executed = [t for t in self.trade_log if t.get("status") == "executed"]
        blocked = [t for t in self.trade_log if t.get("status") == "blocked"]
        buys = [t for t in executed if t.get("side") == "BUY"]
        sells = [t for t in executed if t.get("side") == "SELL"]

        return {
            "total_signals": len(self.signals_log),
            "total_trades": len(executed),
            "blocked_trades": len(blocked),
            "buy_trades": len(buys),
            "sell_trades": len(sells),
            "is_running": self.is_running,
        }


# Singleton
trading_loop = TradingLoop()
