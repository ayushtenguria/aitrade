"""Technical indicator computation service using yfinance + ta library."""

import yfinance as yf
import pandas as pd
import ta
from loguru import logger
from app.services.market.market_data import get_yf_symbol


def compute_indicators(symbol: str, period: str = "6mo", interval: str = "1d") -> dict:
    """Fetch historical data and compute comprehensive technical indicators."""
    yf_sym = get_yf_symbol(symbol)
    ticker = yf.Ticker(yf_sym)
    df = ticker.history(period=period, interval=interval)

    if df.empty or len(df) < 30:
        raise ValueError(f"Insufficient data for {symbol}: {len(df)} rows")

    close = df["Close"]
    high = df["High"]
    low = df["Low"]
    volume = df["Volume"]

    # --- Momentum ---
    rsi = ta.momentum.RSIIndicator(close, window=14)
    stoch = ta.momentum.StochasticOscillator(high, low, close, window=14)
    williams = ta.momentum.WilliamsRIndicator(high, low, close, lbp=14)
    roc = ta.momentum.ROCIndicator(close, window=12)

    # --- Trend ---
    macd = ta.trend.MACD(close)
    adx = ta.trend.ADXIndicator(high, low, close, window=14)
    sma_20 = ta.trend.SMAIndicator(close, window=20)
    sma_50 = ta.trend.SMAIndicator(close, window=50)
    ema_12 = ta.trend.EMAIndicator(close, window=12)
    ema_26 = ta.trend.EMAIndicator(close, window=26)

    # --- Volatility ---
    bb = ta.volatility.BollingerBands(close, window=20)
    atr = ta.volatility.AverageTrueRange(high, low, close, window=14)

    # --- Volume ---
    obv = ta.volume.OnBalanceVolumeIndicator(close, volume)
    volume_sma = volume.rolling(window=20).mean()

    # Get latest values
    latest = {
        "momentum": {
            "rsi": round(rsi.rsi().iloc[-1], 2),
            "stoch_k": round(stoch.stoch().iloc[-1], 2),
            "stoch_d": round(stoch.stoch_signal().iloc[-1], 2),
            "williams_r": round(williams.williams_r().iloc[-1], 2),
            "roc": round(roc.roc().iloc[-1], 2),
        },
        "trend": {
            "macd_line": round(macd.macd().iloc[-1], 2),
            "macd_signal": round(macd.macd_signal().iloc[-1], 2),
            "macd_histogram": round(macd.macd_diff().iloc[-1], 2),
            "adx": round(adx.adx().iloc[-1], 2),
            "sma_20": round(sma_20.sma_indicator().iloc[-1], 2),
            "sma_50": round(sma_50.sma_indicator().iloc[-1], 2),
            "ema_12": round(ema_12.ema_indicator().iloc[-1], 2),
            "ema_26": round(ema_26.ema_indicator().iloc[-1], 2),
            "price_vs_sma20": round((close.iloc[-1] / sma_20.sma_indicator().iloc[-1] - 1) * 100, 2),
            "price_vs_sma50": round((close.iloc[-1] / sma_50.sma_indicator().iloc[-1] - 1) * 100, 2),
        },
        "volatility": {
            "bb_upper": round(bb.bollinger_hband().iloc[-1], 2),
            "bb_middle": round(bb.bollinger_mavg().iloc[-1], 2),
            "bb_lower": round(bb.bollinger_lband().iloc[-1], 2),
            "bb_width": round(bb.bollinger_wband().iloc[-1], 4),
            "atr": round(atr.average_true_range().iloc[-1], 2),
        },
        "volume": {
            "current_volume": int(volume.iloc[-1]),
            "avg_volume_20": int(volume_sma.iloc[-1]) if pd.notna(volume_sma.iloc[-1]) else 0,
            "volume_ratio": round(volume.iloc[-1] / volume_sma.iloc[-1], 2) if volume_sma.iloc[-1] > 0 else 0,
            "obv": int(obv.on_balance_volume().iloc[-1]),
        },
        "price_summary": {
            "current_price": round(close.iloc[-1], 2),
            "open_today": round(df["Open"].iloc[-1], 2),
            "high_today": round(high.iloc[-1], 2),
            "low_today": round(low.iloc[-1], 2),
            "prev_close": round(close.iloc[-2], 2) if len(close) > 1 else 0,
            "change_pct": round((close.iloc[-1] / close.iloc[-2] - 1) * 100, 2) if len(close) > 1 else 0,
            "high_52w": round(high.tail(min(252, len(high))).max(), 2),
            "low_52w": round(low.tail(min(252, len(low))).min(), 2),
            "data_points": len(df),
        },
        "recent_candles": [
            {
                "date": str(df.index[i].date()) if hasattr(df.index[i], 'date') else str(df.index[i]),
                "open": round(df["Open"].iloc[i], 2),
                "high": round(df["High"].iloc[i], 2),
                "low": round(df["Low"].iloc[i], 2),
                "close": round(df["Close"].iloc[i], 2),
                "volume": int(df["Volume"].iloc[i]),
            }
            for i in range(-5, 0)
        ],
    }

    logger.info(f"Computed indicators for {symbol}: RSI={latest['momentum']['rsi']}, MACD={latest['trend']['macd_histogram']}")
    return latest
