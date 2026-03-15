from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, HTTPException
from app.services.market.market_data import market_engine, get_yf_symbol, SYMBOL_MAP
from loguru import logger
from datetime import datetime
import json

router = APIRouter(prefix="/market", tags=["market"])


@router.get("/quote/{symbol}")
async def get_quote(symbol: str):
    """Get latest quote for a symbol (from live feed or fresh fetch)."""
    tick = await market_engine.get_latest_tick(symbol)
    if tick:
        return tick

    # Fallback: fetch directly from yfinance
    try:
        import yfinance as yf

        yf_sym = get_yf_symbol(symbol)
        ticker = yf.Ticker(yf_sym)
        info = ticker.fast_info
        return {
            "symbol": symbol,
            "last_price": round(info.last_price, 2),
            "open": round(info.open, 2),
            "high": round(info.day_high, 2),
            "low": round(info.day_low, 2),
            "close": round(info.previous_close, 2),
            "volume": int(info.last_volume) if info.last_volume else 0,
            "change": round(info.last_price - info.previous_close, 2),
            "change_percent": round(
                (info.last_price - info.previous_close) / info.previous_close * 100, 2
            ) if info.previous_close else 0,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"Quote fetch failed for {symbol}: {e}")
        return {"symbol": symbol, "message": f"Failed to fetch quote: {str(e)}"}


@router.get("/quotes")
async def get_multiple_quotes(
    symbols: str = Query("NIFTY 50,NIFTY BANK,RELIANCE,TCS,INFY,HDFCBANK"),
):
    """Get quotes for multiple symbols (comma-separated)."""
    symbol_list = [s.strip() for s in symbols.split(",")]
    results = {}

    # Try live feed first
    missing = []
    for s in symbol_list:
        tick = await market_engine.get_latest_tick(s)
        if tick:
            results[s] = tick
        else:
            missing.append(s)

    # Fetch missing from yfinance
    if missing:
        try:
            import yfinance as yf

            yf_symbols = [get_yf_symbol(s) for s in missing]
            tickers = yf.Tickers(" ".join(yf_symbols))

            for display_sym, yf_sym in zip(missing, yf_symbols):
                try:
                    ticker = tickers.tickers.get(yf_sym)
                    if not ticker:
                        continue
                    info = ticker.fast_info
                    results[display_sym] = {
                        "symbol": display_sym,
                        "last_price": round(info.last_price, 2),
                        "open": round(info.open, 2),
                        "high": round(info.day_high, 2),
                        "low": round(info.day_low, 2),
                        "close": round(info.previous_close, 2),
                        "volume": int(info.last_volume) if info.last_volume else 0,
                        "change": round(info.last_price - info.previous_close, 2),
                        "change_percent": round(
                            (info.last_price - info.previous_close)
                            / info.previous_close * 100, 2
                        ) if info.previous_close else 0,
                        "timestamp": datetime.now().isoformat(),
                    }
                except Exception as e:
                    logger.debug(f"Failed to fetch {display_sym}: {e}")
        except Exception as e:
            logger.error(f"Bulk quote fetch failed: {e}")

    return results


@router.get("/history/{symbol}")
async def get_historical_data(
    symbol: str,
    interval: str = Query("1d", description="1m, 5m, 15m, 1h, 1d, 1wk"),
    period: str = Query("3mo", description="1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, max"),
):
    """Get historical OHLCV candle data for charting (via Yahoo Finance)."""
    try:
        import yfinance as yf

        yf_sym = get_yf_symbol(symbol)
        ticker = yf.Ticker(yf_sym)
        hist = ticker.history(period=period, interval=interval)

        if hist.empty:
            raise HTTPException(status_code=404, detail=f"No historical data for {symbol}")

        candles = []
        for idx, row in hist.iterrows():
            if interval in ("1d", "1wk", "1mo"):
                time_str = idx.strftime("%Y-%m-%d")
            else:
                time_str = int(idx.timestamp())

            candles.append({
                "time": time_str,
                "open": round(row["Open"], 2),
                "high": round(row["High"], 2),
                "low": round(row["Low"], 2),
                "close": round(row["Close"], 2),
                "volume": int(row.get("Volume", 0)),
            })

        return {"symbol": symbol, "interval": interval, "period": period, "data": candles}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Historical data failed for {symbol}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/ticks")
async def get_all_ticks():
    """Get all latest tick data from live feed."""
    return await market_engine.get_all_ticks()


@router.get("/instruments")
async def get_available_instruments():
    """Get list of supported instrument symbols."""
    return {sym: yf_sym for sym, yf_sym in SYMBOL_MAP.items()}


@router.websocket("/ws")
async def market_websocket(websocket: WebSocket):
    """WebSocket endpoint for real-time market data streaming."""
    await websocket.accept()
    logger.info("Client connected to market WebSocket")

    async def send_tick(tick_data: dict):
        try:
            await websocket.send_json(tick_data)
        except Exception:
            pass

    market_engine.subscribe(send_tick)

    try:
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            if msg.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        market_engine.unsubscribe(send_tick)
        logger.info("Client disconnected from market WebSocket")
