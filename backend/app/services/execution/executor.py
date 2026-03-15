from datetime import datetime
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.trade import Trade, TradeSide, TradeMode
from app.models.mock_trade import MockTrade
from app.models.position import Position
from app.services.broker.kite_service import kite_service
from app.services.risk.risk_manager import risk_manager


class ExecutionEngine:
    """Handles order execution for both mock and live trading."""

    def __init__(self):
        self.mode = "mock"  # mock or live

    def set_mode(self, mode: str):
        self.mode = mode
        logger.info(f"Execution mode set to: {mode}")

    async def execute_signal(
        self,
        db: AsyncSession,
        symbol: str,
        side: str,
        quantity: int,
        price: float,
        strategy_name: str,
        order_type: str = "market",
        capital: float = 100000.0,
    ) -> dict:
        """Execute a trading signal after risk check."""
        from sqlalchemy import select

        current_mode = "mock" if self.mode == "mock" else "live"

        # For SELL, check we actually have a position
        if side.upper() == "SELL":
            result = await db.execute(
                select(Position).where(Position.symbol == symbol, Position.mode == current_mode)
            )
            position = result.scalar_one_or_none()
            if not position or position.quantity <= 0:
                return {"status": "blocked", "reason": f"No open position for {symbol} to sell"}
            # Cap sell quantity to what we actually hold
            quantity = min(quantity, position.quantity)

        # Sync open positions count for risk manager
        pos_result = await db.execute(
            select(Position).where(Position.mode == current_mode)
        )
        risk_manager.update_position_count(len(pos_result.scalars().all()))

        # Risk check
        allowed, reason = risk_manager.check_trade(
            symbol, side, quantity, price, capital
        )
        if not allowed:
            logger.warning(f"Trade blocked by risk manager: {reason}")
            return {"status": "blocked", "reason": reason}

        if self.mode == "mock":
            return await self._execute_mock(
                db, symbol, side, quantity, price, strategy_name
            )
        else:
            return await self._execute_live(
                db, symbol, side, quantity, price, strategy_name, order_type
            )

    async def _execute_mock(
        self,
        db: AsyncSession,
        symbol: str,
        side: str,
        quantity: int,
        price: float,
        strategy_name: str,
    ) -> dict:
        """Paper trading — record trade without real execution."""
        mock_trade = MockTrade(
            symbol=symbol,
            side=side.lower(),
            quantity=quantity,
            entry_price=price,
            strategy_name=strategy_name,
        )
        db.add(mock_trade)

        trade = Trade(
            symbol=symbol,
            side=TradeSide.BUY if side.upper() == "BUY" else TradeSide.SELL,
            quantity=quantity,
            entry_price=price,
            strategy_name=strategy_name,
            mode=TradeMode.MOCK,
        )
        db.add(trade)

        # Update position
        await self._update_position(db, symbol, side, quantity, price, "mock", strategy_name)

        await db.commit()
        logger.info(f"[MOCK] {side} {quantity} {symbol} @ {price}")
        return {"status": "executed", "mode": "mock", "trade_id": trade.id}

    async def _execute_live(
        self,
        db: AsyncSession,
        symbol: str,
        side: str,
        quantity: int,
        price: float,
        strategy_name: str,
        order_type: str = "market",
    ) -> dict:
        """Live trading — execute via broker API."""
        try:
            order_id = kite_service.place_order(
                symbol=symbol,
                side=side,
                quantity=quantity,
                order_type=order_type,
                price=price,
            )

            trade = Trade(
                symbol=symbol,
                side=TradeSide.BUY if side.upper() == "BUY" else TradeSide.SELL,
                quantity=quantity,
                entry_price=price,
                strategy_name=strategy_name,
                mode=TradeMode.LIVE,
                order_type=order_type,
            )
            db.add(trade)

            await self._update_position(db, symbol, side, quantity, price, "live", strategy_name)
            await db.commit()

            logger.info(f"[LIVE] {side} {quantity} {symbol} @ {price} — order: {order_id}")
            return {"status": "executed", "mode": "live", "order_id": order_id}

        except Exception as e:
            logger.error(f"Live execution failed: {e}")
            return {"status": "failed", "error": str(e)}

    async def _update_position(
        self,
        db: AsyncSession,
        symbol: str,
        side: str,
        quantity: int,
        price: float,
        mode: str,
        strategy_name: str,
    ):
        """Update or create position record."""
        from sqlalchemy import select

        result = await db.execute(
            select(Position).where(
                Position.symbol == symbol, Position.mode == mode
            )
        )
        position = result.scalar_one_or_none()

        if side.upper() == "BUY":
            if position:
                total_qty = position.quantity + quantity
                position.avg_price = (
                    (position.avg_price * position.quantity + price * quantity) / total_qty
                )
                position.quantity = total_qty
            else:
                position = Position(
                    symbol=symbol,
                    quantity=quantity,
                    avg_price=price,
                    mode=mode,
                    strategy_name=strategy_name,
                )
                db.add(position)
        elif side.upper() == "SELL" and position:
            position.quantity -= quantity
            pnl = (price - position.avg_price) * quantity
            risk_manager.record_pnl(pnl)
            if position.quantity <= 0:
                await db.delete(position)


# Singleton
execution_engine = ExecutionEngine()
