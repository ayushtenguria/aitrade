from pydantic import BaseModel
from typing import Optional


class PositionResponse(BaseModel):
    id: int
    symbol: str
    quantity: int
    avg_price: float
    current_price: Optional[float] = None
    unrealized_pnl: float = 0.0
    mode: str
    strategy_name: Optional[str] = None

    model_config = {"from_attributes": True}
