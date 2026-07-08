"""Central config for the ETL service."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import List


def _split_env(name: str, default: str) -> List[str]:
    raw = os.getenv(name, default)
    return [t.strip() for t in raw.split(",") if t.strip()]


@dataclass
class Settings:
    db_host: str = os.getenv("DB_HOST", "localhost")
    db_port: int = int(os.getenv("DB_PORT", "5432"))
    db_user: str = os.getenv("DB_USER", "portfolio")
    db_password: str = os.getenv("DB_PASSWORD", "portfolio")
    db_name: str = os.getenv("DB_NAME", "portfolio")

    tickers: List[str] = field(
        default_factory=lambda: _split_env(
            "TICKERS",
            "HEIJM.AS,AD.AS,INGA.AS,ASML.AS,SHELL.AS,PHIA.AS,AAPL,MSFT,KO,JPM",
        )
    )

    refresh_cron: str = os.getenv("REFRESH_CRON", "0 6 * * *")
    run_on_startup: bool = os.getenv("RUN_ON_STARTUP", "true").lower() == "true"

    price_history_period: str = os.getenv("PRICE_HISTORY_PERIOD", "5y")

    # yfinance throttling / retry
    yf_request_delay_sec: float = float(os.getenv("YF_REQUEST_DELAY_SEC", "1.5"))
    yf_max_attempts: int = int(os.getenv("YF_MAX_ATTEMPTS", "5"))
    yf_backoff_min_sec: float = float(os.getenv("YF_BACKOFF_MIN_SEC", "5"))
    yf_backoff_max_sec: float = float(os.getenv("YF_BACKOFF_MAX_SEC", "60"))
    yf_impersonate: str = os.getenv("YF_IMPERSONATE", "chrome")

    @property
    def db_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


settings = Settings()
