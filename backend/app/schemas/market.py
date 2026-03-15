from pydantic import BaseModel
from typing import Optional


class TickData(BaseModel):
    symbol: str
    last_price: float
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    close: Optional[float] = None
    volume: Optional[int] = None
    timestamp: Optional[str] = None


class MarketSubscription(BaseModel):
    instruments: list[str]
