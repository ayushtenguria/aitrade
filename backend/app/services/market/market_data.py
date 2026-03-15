import asyncio
import json
import threading
import time
from datetime import datetime
from typing import Callable, Optional
from loguru import logger
from app.core.redis import redis_client

# Yahoo Finance symbol mapping for NSE stocks
# NSE stocks use .NS suffix, indices use different tickers
SYMBOL_MAP = {
    "NIFTY 50": "^NSEI",
    "NIFTY BANK": "^NSEBANK",
    "SENSEX": "^BSESN",
    "RELIANCE": "RELIANCE.NS",
    "TCS": "TCS.NS",
    "INFY": "INFY.NS",
    "HDFCBANK": "HDFCBANK.NS",
    "ICICIBANK": "ICICIBANK.NS",
    "SBIN": "SBIN.NS",
    "ITC": "ITC.NS",
    "HINDUNILVR": "HINDUNILVR.NS",
    "BAJFINANCE": "BAJFINANCE.NS",
    "BHARTIARTL": "BHARTIARTL.NS",
    "LT": "LT.NS",
    "TATAMOTORS": "TATAMOTORS.NS",
}


def get_yf_symbol(symbol: str) -> str:
    """Convert display symbol to Yahoo Finance ticker."""
    if symbol in SYMBOL_MAP:
        return SYMBOL_MAP[symbol]
    if not symbol.endswith(".NS") and not symbol.startswith("^"):
        return f"{symbol}.NS"
    return symbol


class MarketDataEngine:
    """Market data engine using Yahoo Finance for free real-time-ish quotes and history."""

    def __init__(self):
        self.subscribers: list[Callable] = []
        self.latest_ticks: dict = {}
        self.is_running = False
        self._poll_thread: Optional[threading.Thread] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self.watched_symbols: list[str] = [
            "NIFTY 50", "NIFTY BANK", "RELIANCE", "TCS", "INFY", "HDFCBANK",
        ]
        self.poll_interval = 10  # seconds between quote refreshes

    def subscribe(self, callback: Callable):
        self.subscribers.append(callback)

    def unsubscribe(self, callback: Callable):
        if callback in self.subscribers:
            self.subscribers.remove(callback)

    def _poll_quotes(self):
        """Background thread: polls Yahoo Finance for latest quotes."""
        import yfinance as yf

        while self.is_running:
            try:
                yf_symbols = [get_yf_symbol(s) for s in self.watched_symbols]
                tickers = yf.Tickers(" ".join(yf_symbols))

                for display_symbol, yf_sym in zip(self.watched_symbols, yf_symbols):
                    try:
                        ticker = tickers.tickers.get(yf_sym)
                        if not ticker:
                            continue
                        info = ticker.fast_info
                        processed = {
                            "symbol": display_symbol,
                            "last_price": round(info.last_price, 2),
                            "open": round(info.open, 2),
                            "high": round(info.day_high, 2),
                            "low": round(info.day_low, 2),
                            "close": round(info.previous_close, 2),
                            "volume": int(info.last_volume) if info.last_volume else 0,
                            "change": round(info.last_price - info.previous_close, 2),
                            "change_percent": round(
                                (info.last_price - info.previous_close)
                                / info.previous_close
                                * 100,
                                2,
                            ) if info.previous_close else 0,
                            "timestamp": datetime.now().isoformat(),
                        }
                        self.latest_ticks[display_symbol] = processed

                        # Broadcast to async subscribers
                        if self._loop and self._loop.is_running():
                            asyncio.run_coroutine_threadsafe(
                                self._broadcast(processed), self._loop
                            )
                    except Exception as e:
                        logger.debug(f"Quote fetch failed for {display_symbol}: {e}")

            except Exception as e:
                logger.error(f"Quote polling error: {e}")

            time.sleep(self.poll_interval)

    async def _broadcast(self, tick_data: dict):
        """Broadcast tick to all subscribers and cache in Redis."""
        symbol = tick_data.get("symbol", "")
        try:
            await redis_client.set(f"tick:{symbol}", json.dumps(tick_data), ex=120)
        except Exception:
            pass

        for callback in self.subscribers:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(tick_data)
                else:
                    callback(tick_data)
            except Exception as e:
                logger.error(f"Error in tick subscriber: {e}")

    async def on_tick(self, tick_data: dict):
        """Process incoming tick data (manual/external feed)."""
        symbol = tick_data.get("symbol", "")
        self.latest_ticks[symbol] = {**tick_data, "timestamp": datetime.now().isoformat()}
        await self._broadcast(tick_data)

    def start(self, **kwargs):
        """Start the market data engine with Yahoo Finance polling."""
        self.is_running = True
        try:
            self._loop = asyncio.get_running_loop()
        except RuntimeError:
            self._loop = None

        self._poll_thread = threading.Thread(target=self._poll_quotes, daemon=True)
        self._poll_thread.start()
        logger.info(
            f"Market Data Engine started — polling {len(self.watched_symbols)} symbols every {self.poll_interval}s"
        )

    def stop(self):
        self.is_running = False
        self._poll_thread = None
        logger.info("Market Data Engine stopped")

    async def get_latest_tick(self, symbol: str) -> Optional[dict]:
        if symbol in self.latest_ticks:
            return self.latest_ticks[symbol]
        try:
            cached = await redis_client.get(f"tick:{symbol}")
            if cached:
                return json.loads(cached)
        except Exception:
            pass
        return None

    async def get_all_ticks(self) -> dict:
        return self.latest_ticks

    def add_symbol(self, symbol: str):
        if symbol not in self.watched_symbols:
            self.watched_symbols.append(symbol)

    def remove_symbol(self, symbol: str):
        if symbol in self.watched_symbols:
            self.watched_symbols.remove(symbol)


# Singleton
market_engine = MarketDataEngine()
