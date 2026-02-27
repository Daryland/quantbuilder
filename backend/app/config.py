from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    # Alpaca
    alpaca_api_key: str = ""
    alpaca_secret_key: str = ""
    alpaca_paper: bool = True
    alpaca_base_url: str = "https://paper-api.alpaca.markets"
    alpaca_data_url: str = "https://data.alpaca.markets"

    # Database
    database_url: str = "sqlite:///./quantbuilder.db"

    # App
    secret_key: str = "changeme-please-set-in-env"
    debug: bool = True
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # Risk defaults
    risk_max_daily_loss_pct: float = 0.02
    risk_max_drawdown_pct: float = 0.15
    risk_max_drawdown_reduce_pct: float = 0.10
    risk_max_positions: int = 20
    risk_max_single_position_pct: float = 0.05
    risk_max_sector_pct: float = 0.20
    risk_max_correlation: float = 0.70
    risk_max_equities_pct: float = 0.65
    risk_max_options_pct: float = 0.30
    risk_max_crypto_pct: float = 0.15
    risk_default_risk_per_trade: float = 0.005
    risk_max_risk_per_trade: float = 0.02

    # Scheduler timezone
    scheduler_timezone: str = "America/New_York"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


settings = Settings()
