from kiteconnect import KiteConnect, KiteTicker
from app.core.config import get_settings
from loguru import logger
from typing import Optional

settings = get_settings()


class KiteService:
    def __init__(self):
        self.kite = KiteConnect(api_key=settings.kite_api_key)
        self.ticker: Optional[KiteTicker] = None
        self.access_token: Optional[str] = None

    def get_login_url(self) -> str:
        return self.kite.login_url()

    def generate_session(self, request_token: str) -> dict:
        try:
            data = self.kite.generate_session(
                request_token, api_secret=settings.kite_api_secret
            )
            self.access_token = data["access_token"]
            self.kite.set_access_token(self.access_token)
            logger.info("Kite session generated successfully")
            return data
        except Exception as e:
            logger.error(f"Failed to generate Kite session: {e}")
            raise

    def set_access_token(self, token: str):
        self.access_token = token
        self.kite.set_access_token(token)

    def get_portfolio(self) -> dict:
        try:
            holdings = self.kite.holdings()
            positions = self.kite.positions()
            return {"holdings": holdings, "positions": positions}
        except Exception as e:
            logger.error(f"Failed to fetch portfolio: {e}")
            raise

    def place_order(
        self,
        symbol: str,
        side: str,
        quantity: int,
        order_type: str = "MARKET",
        price: float = 0,
        trigger_price: float = 0,
    ) -> str:
        try:
            order_id = self.kite.place_order(
                variety=self.kite.VARIETY_REGULAR,
                exchange=self.kite.EXCHANGE_NSE,
                tradingsymbol=symbol,
                transaction_type=(
                    self.kite.TRANSACTION_TYPE_BUY
                    if side.upper() == "BUY"
                    else self.kite.TRANSACTION_TYPE_SELL
                ),
                quantity=quantity,
                product=self.kite.PRODUCT_MIS,
                order_type=getattr(self.kite, f"ORDER_TYPE_{order_type.upper()}"),
                price=price if order_type.upper() == "LIMIT" else None,
                trigger_price=(
                    trigger_price if order_type.upper() == "SL" else None
                ),
            )
            logger.info(f"Order placed: {order_id} for {symbol}")
            return order_id
        except Exception as e:
            logger.error(f"Failed to place order: {e}")
            raise

    def cancel_order(self, order_id: str):
        try:
            self.kite.cancel_order(
                variety=self.kite.VARIETY_REGULAR, order_id=order_id
            )
            logger.info(f"Order cancelled: {order_id}")
        except Exception as e:
            logger.error(f"Failed to cancel order: {e}")
            raise

    def get_order_status(self, order_id: str) -> dict:
        try:
            orders = self.kite.orders()
            for order in orders:
                if order["order_id"] == order_id:
                    return order
            return {}
        except Exception as e:
            logger.error(f"Failed to get order status: {e}")
            raise

    def get_instruments(self, exchange: str = "NSE") -> list:
        return self.kite.instruments(exchange)

    def get_quote(self, instruments: list[str]) -> dict:
        return self.kite.quote(instruments)


# Singleton
kite_service = KiteService()
