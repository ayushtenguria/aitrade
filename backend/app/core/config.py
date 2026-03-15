from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    app_env: str = "development"
    app_secret_key: str = "change-this-to-a-random-secret-key"
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    # Database
    database_url: str = "postgresql://postgres:postgres@localhost:5432/aitrade"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Kite Connect
    kite_api_key: str = ""
    kite_api_secret: str = ""
    kite_redirect_url: str = "http://localhost:8000/api/auth/kite/callback"

    # Gemini AI
    gemini_api_key: str = ""

    # Trading Config
    default_trading_mode: str = "mock"
    max_risk_per_trade_percent: float = 2.0
    max_daily_loss_percent: float = 3.0
    max_open_positions: int = 5
    max_daily_loss_amount: float = 5000.0

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
