import asyncio
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from loguru import logger

from app.core.database import get_db
from app.schemas.ai import (
    AIPredictionRequest,
    AIPredictionResponse,
    AIInsightRequest,
    AIInsightResponse,
)
from app.services.ai.gemini_service import ai_service
from app.services.ai.indicator_service import compute_indicators
from app.services.market.market_data import market_engine
from app.services.strategy.strategy_engine import strategy_engine
from app.services.execution.executor import execution_engine
from app.services.risk.risk_manager import risk_manager
from app.models.strategy import Strategy, StrategyStatus
from app.models.trade import Trade

router = APIRouter(prefix="/ai", tags=["ai"])


# --- Schemas ---

class AIStrategyRequest(BaseModel):
    symbol: str
    period: str = "6mo"
    interval: str = "1d"
    risk_tolerance: str = "moderate"  # conservative, moderate, aggressive
    trading_style: str = "swing"  # scalp, day, swing, position


class AutoTradeRequest(BaseModel):
    symbol: str
    mode: str = "mock"
    risk_tolerance: str = "moderate"
    trading_style: str = "swing"
    auto_adjust: bool = True  # AI monitors and adjusts strategy


# --- Endpoints ---

@router.post("/predict", response_model=AIPredictionResponse)
async def predict(request: AIPredictionRequest):
    """Get AI price movement prediction with full indicator analysis."""
    try:
        indicators = await asyncio.to_thread(compute_indicators, request.symbol)
        market_data = indicators.get("price_summary", {})
        market_data["last_price"] = market_data.get("current_price", 0)
        result = await ai_service.predict_movement(request.symbol, market_data, indicators)
        return result
    except Exception as e:
        logger.error(f"Predict failed: {e}")
        return AIPredictionResponse(
            symbol=request.symbol, prediction="Neutral", confidence=0.0, reasoning=str(e)
        )


@router.post("/insight", response_model=AIInsightResponse)
async def insight(request: AIInsightRequest):
    result = await ai_service.get_insight(request.symbol, request.strategy_name, request.question)
    return result


@router.post("/generate-strategy")
async def generate_strategy(request: AIStrategyRequest, db: AsyncSession = Depends(get_db)):
    """AI analyzes market data and generates a complete trading strategy."""
    try:
        # Step 1: Compute indicators
        logger.info(f"Computing indicators for {request.symbol}...")
        indicators = await asyncio.to_thread(
            compute_indicators, request.symbol, request.period, request.interval
        )

        # Step 2: AI generates strategy rules
        logger.info(f"AI generating strategy for {request.symbol}...")
        rules = await ai_service.generate_strategy(
            request.symbol, indicators, request.risk_tolerance, request.trading_style
        )

        # Step 3: Save to database
        strategy = Strategy(
            name=rules["strategy_name"],
            description=rules.get("description", "AI-generated strategy"),
            strategy_type="ai_generated",
            status=StrategyStatus.STOPPED,
            config={
                "symbol": request.symbol,
                "rules": rules,
                "indicators_snapshot": indicators,
                "risk_tolerance": request.risk_tolerance,
                "trading_style": request.trading_style,
            },
            instruments=[request.symbol],
        )
        db.add(strategy)
        await db.commit()
        await db.refresh(strategy)

        # Step 4: Register with strategy engine
        _register_ai_strategy(strategy)

        return {
            "strategy_id": strategy.id,
            "strategy_name": rules["strategy_name"],
            "description": rules.get("description"),
            "buy_conditions": rules.get("buy_conditions", []),
            "sell_conditions": rules.get("sell_conditions", []),
            "condition_logic": rules.get("condition_logic", "AND"),
            "stop_loss_pct": rules.get("stop_loss_pct"),
            "take_profit_pct": rules.get("take_profit_pct"),
            "confidence": rules.get("confidence"),
            "reasoning": rules.get("reasoning"),
            "indicators": indicators,
        }

    except Exception as e:
        logger.error(f"Strategy generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/auto-trade")
async def auto_trade(request: AutoTradeRequest, db: AsyncSession = Depends(get_db)):
    """One-click: AI analyzes market, creates strategy, and starts auto-trading."""
    try:
        # Step 1: Compute indicators
        logger.info(f"[AUTO-TRADE] Analyzing {request.symbol}...")
        indicators = await asyncio.to_thread(compute_indicators, request.symbol)

        # Step 2: AI generates strategy
        logger.info(f"[AUTO-TRADE] Generating strategy for {request.symbol}...")
        rules = await ai_service.generate_strategy(
            request.symbol, indicators, request.risk_tolerance, request.trading_style
        )

        # Step 3: Save strategy
        strategy = Strategy(
            name=f"AI Auto: {rules['strategy_name']}",
            description=rules.get("description", "AI auto-trading strategy"),
            strategy_type="ai_generated",
            status=StrategyStatus.ACTIVE,
            config={
                "symbol": request.symbol,
                "rules": rules,
                "indicators_snapshot": indicators,
                "risk_tolerance": request.risk_tolerance,
                "trading_style": request.trading_style,
                "auto_adjust": request.auto_adjust,
            },
            instruments=[request.symbol],
        )
        db.add(strategy)
        await db.commit()
        await db.refresh(strategy)

        # Step 4: Register and start strategy
        _register_ai_strategy(strategy, start=True)

        # Step 5: Start market engine, execution, and trading loop
        from app.services.execution.trading_loop import trading_loop

        execution_engine.set_mode(request.mode)
        if not market_engine.is_running:
            market_engine.start()
        strategy_engine.is_running = True
        if not trading_loop.is_running:
            await trading_loop.start()

        # Step 6: Reset risk manager if needed
        if not risk_manager.is_trading_allowed:
            risk_manager.reset_daily()

        return {
            "status": "auto-trading started",
            "strategy_id": strategy.id,
            "strategy_name": strategy.name,
            "symbol": request.symbol,
            "mode": request.mode,
            "rules": {
                "buy_conditions": rules.get("buy_conditions", []),
                "sell_conditions": rules.get("sell_conditions", []),
                "stop_loss_pct": rules.get("stop_loss_pct"),
                "take_profit_pct": rules.get("take_profit_pct"),
            },
            "confidence": rules.get("confidence"),
            "reasoning": rules.get("reasoning"),
        }

    except Exception as e:
        logger.error(f"Auto-trade failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/adjust-strategy/{strategy_id}")
async def adjust_strategy(strategy_id: int, db: AsyncSession = Depends(get_db)):
    """AI reviews strategy performance and adjusts rules."""
    result = await db.execute(select(Strategy).where(Strategy.id == strategy_id))
    strategy = result.scalar_one_or_none()
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")

    symbol = strategy.instruments[0] if strategy.instruments else None
    if not symbol:
        raise HTTPException(status_code=400, detail="Strategy has no instruments")

    try:
        # Get current indicators
        indicators = await asyncio.to_thread(compute_indicators, symbol)

        # Get recent trades for this strategy
        trade_result = await db.execute(
            select(Trade)
            .where(Trade.strategy_name == strategy.name)
            .order_by(Trade.timestamp.desc())
            .limit(50)
        )
        trades = [
            {"symbol": t.symbol, "side": t.side.value, "pnl": t.pnl, "entry_price": t.entry_price, "exit_price": t.exit_price}
            for t in trade_result.scalars().all()
        ]

        current_rules = strategy.config.get("rules", {})

        # AI analyzes and suggests adjustments
        adjustments = await ai_service.analyze_performance(
            symbol, strategy.name, trades, current_rules, indicators
        )

        if adjustments.get("should_modify"):
            # Update strategy rules
            new_rules = {**current_rules}
            if "new_buy_conditions" in adjustments:
                new_rules["buy_conditions"] = adjustments["new_buy_conditions"]
            if "new_sell_conditions" in adjustments:
                new_rules["sell_conditions"] = adjustments["new_sell_conditions"]
            if "stop_loss_pct" in adjustments:
                new_rules["stop_loss_pct"] = adjustments["stop_loss_pct"]
            if "take_profit_pct" in adjustments:
                new_rules["take_profit_pct"] = adjustments["take_profit_pct"]

            strategy.config = {
                **strategy.config,
                "rules": new_rules,
                "last_adjustment": indicators.get("price_summary", {}),
            }
            await db.commit()

            # Re-register strategy with new rules
            _register_ai_strategy(strategy, start=strategy.status == StrategyStatus.ACTIVE)

        return {
            "adjusted": adjustments.get("should_modify", False),
            "reasoning": adjustments.get("reasoning", ""),
            "current_rules": strategy.config.get("rules", {}),
        }

    except Exception as e:
        logger.error(f"Strategy adjustment failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def _register_ai_strategy(strategy: Strategy, start: bool = False):
    """Register an AI-generated strategy with the strategy engine."""
    from strategies.ai_generated_strategy import DynamicAIStrategy

    rules = strategy.config.get("rules", {})
    ai_strategy = DynamicAIStrategy(name=strategy.name, config=rules)

    # Pre-load historical data so it can generate signals immediately
    symbol = strategy.instruments[0] if strategy.instruments else None
    if symbol:
        try:
            import yfinance as yf
            from app.services.market.market_data import get_yf_symbol

            yf_sym = get_yf_symbol(symbol)
            hist = yf.Ticker(yf_sym).history(period="6mo", interval="1d")
            candles = [
                {
                    "open": row["Open"],
                    "high": row["High"],
                    "low": row["Low"],
                    "close": row["Close"],
                    "volume": row["Volume"],
                }
                for _, row in hist.iterrows()
            ]
            ai_strategy.preload_history(symbol, candles)
        except Exception as e:
            logger.warning(f"Failed to preload history for {symbol}: {e}")

    strategy_engine.register_strategy(ai_strategy)
    if start:
        ai_strategy.start()
        strategy_engine.is_running = True
