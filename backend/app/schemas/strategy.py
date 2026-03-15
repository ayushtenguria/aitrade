from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class StrategyBase(BaseModel):
    name: str
    description: Optional[str] = None
    strategy_type: str
    config: dict = {}
    instruments: list = []


class StrategyCreate(StrategyBase):
    pass


class StrategyUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    config: Optional[dict] = None
    instruments: Optional[list] = None
    status: Optional[str] = None


class StrategyResponse(StrategyBase):
    id: int
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}
