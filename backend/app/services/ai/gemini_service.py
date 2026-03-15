import json
import google.generativeai as genai
from app.core.config import get_settings
from loguru import logger
from typing import Optional

settings = get_settings()


def _parse_json_response(text: str) -> dict:
    """Extract JSON from Gemini response, handling markdown code blocks."""
    text = text.strip()
    if "```" in text:
        # Try ```json first, then plain ```
        if "```json" in text:
            text = text.split("```json")[-1].split("```")[0].strip()
        else:
            text = text.split("```")[1].split("```")[0].strip()
    return json.loads(text)


class GeminiAIService:
    """AI service using Gemini for market analysis, predictions, and strategy generation."""

    def __init__(self):
        if settings.gemini_api_key:
            genai.configure(api_key=settings.gemini_api_key)
            self.model = genai.GenerativeModel("gemini-2.0-flash")
        else:
            self.model = None
            logger.warning("Gemini API key not configured")

    async def predict_movement(
        self, symbol: str, market_data: dict, indicators: dict
    ) -> dict:
        if not self.model:
            return {"symbol": symbol, "prediction": "Neutral", "confidence": 0.0, "reasoning": "AI not configured"}

        prompt = f"""You are an expert financial analyst. Analyze the following market data and provide a prediction.

Symbol: {symbol}
Current Price: {market_data.get('last_price', 'N/A')}
Open: {market_data.get('open', 'N/A')}
High: {market_data.get('high', 'N/A')}
Low: {market_data.get('low', 'N/A')}
Volume: {market_data.get('volume', 'N/A')}

Technical Indicators:
{json.dumps(indicators, indent=2) if isinstance(indicators, dict) else indicators}

Respond in this exact JSON format only:
{{"prediction": "Bullish" or "Bearish" or "Neutral", "confidence": 0.0 to 1.0, "reasoning": "brief explanation"}}
"""
        try:
            response = self.model.generate_content(prompt)
            result = _parse_json_response(response.text)
            return {
                "symbol": symbol,
                "prediction": result.get("prediction", "Neutral"),
                "confidence": float(result.get("confidence", 0.5)),
                "reasoning": result.get("reasoning", ""),
                "indicators": indicators,
            }
        except Exception as e:
            logger.error(f"Gemini prediction failed: {e}")
            return {"symbol": symbol, "prediction": "Neutral", "confidence": 0.0, "reasoning": str(e)}

    async def get_insight(
        self, symbol: str, strategy_name: Optional[str] = None, question: Optional[str] = None
    ) -> dict:
        if not self.model:
            return {"symbol": symbol, "insight": "AI not configured", "recommendations": []}

        prompt = f"""You are an expert algorithmic trading advisor.
Symbol: {symbol}
{"Strategy: " + strategy_name if strategy_name else ""}
{"Question: " + question if question else "Provide general trading insights and recommendations."}

Respond in this exact JSON format only:
{{"insight": "your analysis", "recommendations": ["rec 1", "rec 2", "rec 3"]}}
"""
        try:
            response = self.model.generate_content(prompt)
            result = _parse_json_response(response.text)
            return {"symbol": symbol, "insight": result.get("insight", ""), "recommendations": result.get("recommendations", [])}
        except Exception as e:
            logger.error(f"Gemini insight failed: {e}")
            return {"symbol": symbol, "insight": str(e), "recommendations": []}

    async def generate_strategy(
        self,
        symbol: str,
        indicators: dict,
        risk_tolerance: str = "moderate",
        trading_style: str = "swing",
    ) -> dict:
        """Analyze market data and generate a complete trading strategy with rules."""
        if not self.model:
            raise ValueError("AI service not configured — set GEMINI_API_KEY")

        prompt = f"""You are an expert quantitative trading strategist. Analyze the following technical data for {symbol} and create an automated trading strategy.

=== MARKET DATA FOR {symbol} ===

PRICE SUMMARY:
{json.dumps(indicators.get('price_summary', {}), indent=2)}

MOMENTUM INDICATORS:
{json.dumps(indicators.get('momentum', {}), indent=2)}

TREND INDICATORS:
{json.dumps(indicators.get('trend', {}), indent=2)}

VOLATILITY INDICATORS:
{json.dumps(indicators.get('volatility', {}), indent=2)}

VOLUME INDICATORS:
{json.dumps(indicators.get('volume', {}), indent=2)}

RECENT 5 CANDLES:
{json.dumps(indicators.get('recent_candles', []), indent=2)}

=== REQUIREMENTS ===
- Risk tolerance: {risk_tolerance}
- Trading style: {trading_style}
- Create specific, executable buy and sell rules using the indicators above
- Each condition must reference a specific indicator name and threshold

=== AVAILABLE INDICATOR NAMES FOR RULES ===
rsi, stoch_k, stoch_d, williams_r, roc,
macd_line, macd_signal, macd_histogram, adx,
sma_20, sma_50, ema_12, ema_26, price_vs_sma20, price_vs_sma50,
bb_upper, bb_middle, bb_lower, bb_width, atr,
volume_ratio, current_price

=== AVAILABLE OPERATORS ===
"<", ">", "<=", ">=", "crosses_above", "crosses_below"

For "crosses_above" and "crosses_below", the "value" field should be another indicator name (e.g., "sma_50") or a number.

Respond ONLY with this exact JSON structure, no other text:
{{
    "strategy_name": "descriptive name for the strategy",
    "description": "1-2 sentence description of what this strategy does and why",
    "indicators_used": ["list", "of", "indicator", "names"],
    "buy_conditions": [
        {{"indicator": "indicator_name", "operator": "<" or ">" etc, "value": number_or_indicator_name, "description": "human readable"}}
    ],
    "sell_conditions": [
        {{"indicator": "indicator_name", "operator": "<" or ">" etc, "value": number_or_indicator_name, "description": "human readable"}}
    ],
    "condition_logic": "AND" or "OR",
    "stop_loss_pct": 2.0,
    "take_profit_pct": 5.0,
    "position_size_pct": 10,
    "confidence": 0.0 to 1.0,
    "reasoning": "detailed explanation of why these rules were chosen based on the current market data"
}}
"""
        try:
            response = self.model.generate_content(prompt)
            result = _parse_json_response(response.text)

            # Validate required fields
            required = ["strategy_name", "buy_conditions", "sell_conditions"]
            for field in required:
                if field not in result:
                    raise ValueError(f"Missing required field: {field}")

            # Set defaults
            result.setdefault("condition_logic", "AND")
            result.setdefault("stop_loss_pct", 2.0)
            result.setdefault("take_profit_pct", 5.0)
            result.setdefault("position_size_pct", 10)
            result.setdefault("confidence", 0.5)
            result.setdefault("indicators_used", [])
            result.setdefault("description", "AI-generated strategy")
            result.setdefault("reasoning", "")

            logger.info(
                f"AI generated strategy '{result['strategy_name']}' for {symbol}: "
                f"{len(result['buy_conditions'])} buy rules, {len(result['sell_conditions'])} sell rules"
            )
            return result

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse AI strategy response: {e}")
            raise ValueError(f"AI returned invalid JSON: {e}")
        except Exception as e:
            logger.error(f"Strategy generation failed: {e}")
            raise

    async def analyze_performance(
        self,
        symbol: str,
        strategy_name: str,
        trades: list,
        current_rules: dict,
        indicators: dict,
    ) -> dict:
        """Analyze strategy performance and suggest improvements."""
        if not self.model:
            return {"adjustments": [], "reasoning": "AI not configured"}

        trade_summary = {
            "total_trades": len(trades),
            "winning_trades": len([t for t in trades if (t.get("pnl") or 0) > 0]),
            "losing_trades": len([t for t in trades if (t.get("pnl") or 0) < 0]),
            "total_pnl": sum(t.get("pnl") or 0 for t in trades),
            "avg_pnl": sum(t.get("pnl") or 0 for t in trades) / max(len(trades), 1),
        }

        prompt = f"""You are a quantitative trading strategy optimizer. Analyze this strategy's performance and suggest adjustments.

Symbol: {symbol}
Strategy: {strategy_name}

CURRENT RULES:
{json.dumps(current_rules, indent=2)}

PERFORMANCE:
{json.dumps(trade_summary, indent=2)}

CURRENT MARKET INDICATORS:
{json.dumps(indicators, indent=2)}

Based on the performance data and current market conditions, suggest specific rule adjustments.

Respond ONLY with this JSON:
{{
    "should_modify": true or false,
    "new_buy_conditions": [same format as current rules],
    "new_sell_conditions": [same format as current rules],
    "stop_loss_pct": number,
    "take_profit_pct": number,
    "reasoning": "explanation of changes"
}}
"""
        try:
            response = self.model.generate_content(prompt)
            return _parse_json_response(response.text)
        except Exception as e:
            logger.error(f"Performance analysis failed: {e}")
            return {"should_modify": False, "reasoning": str(e)}


# Singleton
ai_service = GeminiAIService()
