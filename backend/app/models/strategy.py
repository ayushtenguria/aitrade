from sqlalchemy import Column, Integer, String, DateTime, JSON, Enum as SQLEnum
from sqlalchemy.sql import func
from app.core.database import Base
import enum


class StrategyStatus(str, enum.Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"


class Strategy(Base):
    __tablename__ = "strategies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    strategy_type = Column(String, nullable=False)  # rsi, breakout, moving_average, ai
    status = Column(SQLEnum(StrategyStatus), default=StrategyStatus.STOPPED)
    config = Column(JSON, default={})
    instruments = Column(JSON, default=[])  # list of trading symbols
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
