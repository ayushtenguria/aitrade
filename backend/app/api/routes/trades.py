from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func
from app.core.database import get_db
from app.models.trade import Trade
from app.models.position import Position
from app.schemas.trade import TradeResponse
from app.schemas.position import PositionResponse

router = APIRouter(prefix="/trades", tags=["trades"])


@router.get("/", response_model=list[TradeResponse])
async def list_trades(
    mode: str = Query("mock", description="mock or live"),
    limit: int = Query(50, le=500),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Trade)
        .where(Trade.mode == mode)
        .order_by(desc(Trade.timestamp))
        .limit(limit)
    )
    return result.scalars().all()


@router.get("/positions", response_model=list[PositionResponse])
async def list_positions(
    mode: str = Query("mock"),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Position).where(Position.mode == mode)
    )
    return result.scalars().all()


@router.get("/pnl")
async def get_pnl(
    mode: str = Query("mock"),
    db: AsyncSession = Depends(get_db),
):
    # Realized PnL
    result = await db.execute(
        select(func.sum(Trade.pnl)).where(
            Trade.mode == mode, Trade.pnl.isnot(None)
        )
    )
    realized = result.scalar() or 0.0

    # Unrealized PnL
    result = await db.execute(
        select(func.sum(Position.unrealized_pnl)).where(Position.mode == mode)
    )
    unrealized = result.scalar() or 0.0

    # Trade count
    result = await db.execute(
        select(func.count(Trade.id)).where(Trade.mode == mode)
    )
    trade_count = result.scalar() or 0

    return {
        "realized_pnl": realized,
        "unrealized_pnl": unrealized,
        "total_pnl": realized + unrealized,
        "trade_count": trade_count,
    }
