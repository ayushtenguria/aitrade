from pydantic import BaseModel
from typing import Optional


class AIPredictionRequest(BaseModel):
    symbol: str
    timeframe: str = "1h"


class AIPredictionResponse(BaseModel):
    symbol: str
    prediction: str  # Bullish, Bearish, Neutral
    confidence: float
    reasoning: str
    indicators: Optional[dict] = None


class AIInsightRequest(BaseModel):
    symbol: str
    strategy_name: Optional[str] = None
    question: Optional[str] = None


class AIInsightResponse(BaseModel):
    symbol: str
    insight: str
    recommendations: list[str] = []
