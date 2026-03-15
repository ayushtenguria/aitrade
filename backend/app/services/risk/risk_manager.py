from loguru import logger
from app.core.config import get_settings

settings = get_settings()


class RiskManager:
    """Prevents excessive losses by enforcing risk rules."""

    def __init__(self):
        self.max_risk_per_trade = settings.max_risk_per_trade_percent / 100
        self.max_daily_loss_percent = settings.max_daily_loss_percent / 100
        self.max_open_positions = settings.max_open_positions
        self.max_daily_loss_amount = settings.max_daily_loss_amount

        self.daily_pnl = 0.0
        self.open_positions_count = 0
        self.is_trading_allowed = True

    def check_trade(
        self,
        symbol: str,
        side: str,
        quantity: int,
        price: float,
        capital: float,
    ) -> tuple[bool, str]:
        """Check if a trade passes all risk rules. Returns (allowed, reason)."""

        if not self.is_trading_allowed:
            return False, "Trading is halted (kill switch activated or daily loss limit hit)"

        # Check position limit
        if side.upper() == "BUY" and self.open_positions_count >= self.max_open_positions:
            return False, f"Max open positions ({self.max_open_positions}) reached"

        # Check per-trade risk (always allow at least 1 share — minimum tradeable unit)
        trade_value = quantity * price
        max_trade_value = capital * self.max_risk_per_trade
        if quantity > 1 and trade_value > max_trade_value:
            return (
                False,
                f"Trade value {trade_value:.2f} exceeds max risk per trade {max_trade_value:.2f}",
            )

        # Check daily loss limit
        if self.daily_pnl <= -self.max_daily_loss_amount:
            self.is_trading_allowed = False
            return False, f"Daily loss limit reached: {self.daily_pnl:.2f}"

        return True, "OK"

    def record_pnl(self, pnl: float):
        self.daily_pnl += pnl
        if self.daily_pnl <= -self.max_daily_loss_amount:
            self.is_trading_allowed = False
            logger.warning(f"Daily loss limit hit: {self.daily_pnl:.2f}. Trading halted.")

    def update_position_count(self, count: int):
        self.open_positions_count = count

    def kill_switch(self):
        """Emergency stop — halt all trading."""
        self.is_trading_allowed = False
        logger.warning("KILL SWITCH ACTIVATED — all trading halted")

    def reset_daily(self):
        """Reset daily counters (call at start of trading day)."""
        self.daily_pnl = 0.0
        self.is_trading_allowed = True
        logger.info("Risk manager daily reset")

    def get_status(self) -> dict:
        return {
            "is_trading_allowed": self.is_trading_allowed,
            "daily_pnl": self.daily_pnl,
            "open_positions": self.open_positions_count,
            "max_positions": self.max_open_positions,
            "max_daily_loss": self.max_daily_loss_amount,
        }


# Singleton
risk_manager = RiskManager()
