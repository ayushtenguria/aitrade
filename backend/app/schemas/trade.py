from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class TradeBase(BaseModel):
    symbol: str
    side: str
    quantity: int
    entry_price: float
    strategy_name: str
    order_type: str = "market"
    mode: str = "mock"


class TradeCreate(TradeBase):
    pass


class TradeResponse(TradeBase):
    id: int
    exit_price: Optional[float] = None
    pnl: Optional[float] = None
    timestamp: datetime

    model_config = {"from_attributes": True}


class TradeClose(BaseModel):
    exit_price: float
