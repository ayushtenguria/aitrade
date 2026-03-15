from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.config import get_settings
from app.services.strategy.strategy_engine import strategy_engine
from app.services.market.market_data import market_engine
from app.services.risk.risk_manager import risk_manager
from app.services.execution.executor import execution_engine
from app.services.execution.trading_loop import trading_loop
from app.services.broker.kite_service import kite_service
from app.models.position import Position

settings = get_settings()
router = APIRouter(prefix="/bot", tags=["bot"])


@router.post("/start")
async def start_bot(mode: str = "mock"):
    """Start the trading bot with auto-trading loop."""
    execution_engine.set_mode(mode)
    if not market_engine.is_running:
        market_engine.start()
    strategy_engine.start()
    await trading_loop.start()

    if not risk_manager.is_trading_allowed:
        risk_manager.reset_daily()

    return {
        "status": "running",
        "mode": mode,
        "broker_connected": kite_service.access_token is not None,
        "active_strategies": strategy_engine.get_active_strategies(),
        "trading_loop": trading_loop.is_running,
    }


@router.post("/stop")
async def stop_bot():
    """Stop the trading bot gracefully."""
    await trading_loop.stop()
    strategy_engine.stop()
    market_engine.stop()
    return {"status": "stopped"}


@router.post("/kill")
async def kill_switch(db: AsyncSession = Depends(get_db)):
    """Emergency stop — halt everything and close all positions."""
    await trading_loop.stop()
    risk_manager.kill_switch()
    strategy_engine.stop()
    market_engine.stop()

    result = await db.execute(select(Position))
    positions = result.scalars().all()
    closed = []
    for pos in positions:
        closed.append({"symbol": pos.symbol, "quantity": pos.quantity, "mode": pos.mode})
        await db.delete(pos)

    await db.commit()
    return {
        "status": "killed",
        "positions_closed": closed,
        "message": "All trading halted. All positions closed.",
    }


@router.get("/status")
async def bot_status():
    return {
        "market_engine": {"running": market_engine.is_running},
        "strategy_engine": {
            "running": strategy_engine.is_running,
            "active_strategies": strategy_engine.get_active_strategies(),
        },
        "risk_manager": risk_manager.get_status(),
        "execution_mode": execution_engine.mode,
        "broker_connected": kite_service.access_token is not None,
        "trading_loop": trading_loop.get_stats(),
    }


@router.get("/trade-log")
async def get_trade_log():
    """Get real-time trade execution log."""
    return {
        "trades": trading_loop.get_trade_log(),
        "stats": trading_loop.get_stats(),
    }


@router.get("/signals")
async def get_signals():
    """Get recent strategy signals."""
    return {
        "signals": trading_loop.get_signals_log(),
    }
