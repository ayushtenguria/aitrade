from sqlalchemy import Column, Integer, String, Float, DateTime, Enum as SQLEnum
from sqlalchemy.sql import func
from app.core.database import Base
import enum


class TradeSide(str, enum.Enum):
    BUY = "buy"
    SELL = "sell"


class TradeMode(str, enum.Enum):
    MOCK = "mock"
    LIVE = "live"


class Trade(Base):
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, nullable=False, index=True)
    side = Column(SQLEnum(TradeSide), nullable=False)
    quantity = Column(Integer, nullable=False)
    entry_price = Column(Float, nullable=False)
    exit_price = Column(Float, nullable=True)
    strategy_name = Column(String, nullable=False)
    pnl = Column(Float, nullable=True)
    mode = Column(SQLEnum(TradeMode), default=TradeMode.MOCK)
    order_type = Column(String, default="market")  # market, limit, stop_loss
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
