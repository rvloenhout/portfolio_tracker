"""Extraction layer: pull data from yfinance for a single ticker."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

import pandas as pd
import yfinance as yf
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
    before_sleep_log,
)

from config import settings

log = logging.getLogger(__name__)


class TransientYFError(RuntimeError):
    """Raised when a yfinance response looks like a transient failure (e.g. HTTP 429)."""


_session: Any = None


def _get_session() -> Any:
    """Return a shared HTTP session for yfinance.

    Uses curl_cffi with a browser TLS fingerprint (`YF_IMPERSONATE`) so
    Yahoo/Cloudflare does not block us on the TLS handshake, which is the
    usual root cause of persistent HTTP 429 responses.
    """
    global _session
    if _session is not None:
        return _session

    impersonate = (settings.yf_impersonate or "").strip()
    if not impersonate:
        return None

    try:
        from curl_cffi import requests as curl_requests

        _session = curl_requests.Session(impersonate=impersonate)
        log.info("yfinance HTTP session: curl_cffi impersonate=%s", impersonate)
    except Exception as exc:  # noqa: BLE001
        log.warning("curl_cffi session unavailable (%s); falling back to default", exc)
        _session = None
    return _session


@dataclass
class TickerBundle:
    ticker: str
    info: Dict[str, Any] = field(default_factory=dict)
    prices: pd.DataFrame = field(default_factory=pd.DataFrame)
    income_stmt: pd.DataFrame = field(default_factory=pd.DataFrame)
    balance_sheet: pd.DataFrame = field(default_factory=pd.DataFrame)
    cashflow: pd.DataFrame = field(default_factory=pd.DataFrame)


def fetch_ticker(ticker: str, price_period: str = "5y") -> TickerBundle:
    """Fetch all needed frames for a ticker with backoff on rate-limit."""

    @retry(
        reraise=True,
        retry=retry_if_exception_type(TransientYFError),
        stop=stop_after_attempt(settings.yf_max_attempts),
        wait=wait_exponential_jitter(
            initial=settings.yf_backoff_min_sec,
            max=settings.yf_backoff_max_sec,
        ),
        before_sleep=before_sleep_log(log, logging.WARNING),
    )
    def _do_fetch() -> TickerBundle:
        log.info("Fetching %s", ticker)
        session = _get_session()
        t = yf.Ticker(ticker, session=session) if session is not None else yf.Ticker(ticker)

        info: Dict[str, Any] = {}
        try:
            info = t.info or {}
        except Exception as exc:  # noqa: BLE001
            msg = str(exc)
            if _looks_rate_limited(msg):
                raise TransientYFError(f"info() rate-limited for {ticker}: {msg}") from exc
            log.warning("info() failed for %s: %s", ticker, exc)

        try:
            prices = t.history(period=price_period, auto_adjust=False)
        except Exception as exc:  # noqa: BLE001
            raise TransientYFError(f"history() raised for {ticker}: {exc}") from exc
        if prices is None:
            prices = pd.DataFrame()

        # Strong rate-limit signal: everything empty at once.
        if prices.empty and not info:
            raise TransientYFError(
                f"{ticker}: empty info + empty price history (likely HTTP 429)"
            )

        income = _safe_frame(t.financials)
        balance = _safe_frame(t.balance_sheet)
        cash = _safe_frame(t.cashflow)

        return TickerBundle(
            ticker=ticker,
            info=info,
            prices=prices,
            income_stmt=income,
            balance_sheet=balance,
            cashflow=cash,
        )

    return _do_fetch()


def _looks_rate_limited(msg: str) -> bool:
    lowered = msg.lower()
    return "429" in lowered or "too many requests" in lowered


def _safe_frame(df: Optional[pd.DataFrame]) -> pd.DataFrame:
    if df is None:
        return pd.DataFrame()
    return df
