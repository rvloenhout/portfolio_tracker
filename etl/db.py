"""DB helpers: upserts + engine."""
from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Any, Dict, Iterable, List

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from config import settings

log = logging.getLogger(__name__)

_engine: Engine | None = None


def engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(settings.db_url, pool_pre_ping=True, future=True)
    return _engine


@contextmanager
def connect():
    with engine().begin() as conn:
        yield conn


# ---------------------------------------------------------------------------
# Generic upsert
# ---------------------------------------------------------------------------
def _upsert(conn, table: str, rows: List[Dict[str, Any]], pk_cols: List[str]) -> None:
    if not rows:
        return
    columns = list(rows[0].keys())
    col_csv = ", ".join(columns)
    placeholders = ", ".join(f":{c}" for c in columns)
    updates = ", ".join(f"{c} = EXCLUDED.{c}" for c in columns if c not in pk_cols)
    pk_csv = ", ".join(pk_cols)

    sql = f"""
        INSERT INTO {table} ({col_csv})
        VALUES ({placeholders})
        ON CONFLICT ({pk_csv}) DO UPDATE SET {updates}
    """
    conn.execute(text(sql), rows)


# ---------------------------------------------------------------------------
# Specific writers
# ---------------------------------------------------------------------------
def upsert_ticker(row: Dict[str, Any]) -> None:
    with connect() as conn:
        _upsert(conn, "pa.ticker", [row], ["ticker"])


def upsert_market_snapshot(row: Dict[str, Any]) -> None:
    with connect() as conn:
        _upsert(conn, "pa.market_snapshot", [row], ["ticker"])


def upsert_prices(df: pd.DataFrame) -> None:
    if df is None or df.empty:
        return
    rows = df.to_dict(orient="records")
    # sanitize NaN -> None
    for r in rows:
        for k, v in list(r.items()):
            if pd.isna(v):
                r[k] = None
    with connect() as conn:
        _upsert(conn, "pa.price_daily", rows, ["ticker", "date"])


def upsert_financials(rows: List[Dict[str, Any]]) -> None:
    if not rows:
        return
    with connect() as conn:
        _upsert(conn, "pa.financials_annual", rows, ["ticker", "fiscal_year"])


def upsert_kpis(rows: List[Dict[str, Any]]) -> None:
    if not rows:
        return
    with connect() as conn:
        _upsert(conn, "pa.kpi_annual", rows, ["ticker", "fiscal_year"])


def insert_dq_results(rows: List[Dict[str, Any]]) -> None:
    if not rows:
        return
    rows = [_sanitize(r) for r in rows]
    cols = list(rows[0].keys())
    col_csv = ", ".join(cols)
    ph = ", ".join(f":{c}" for c in cols)
    sql = f"INSERT INTO pa.dq_result ({col_csv}) VALUES ({ph})"
    with connect() as conn:
        conn.execute(text(sql), rows)


def _sanitize(row: Dict[str, Any]) -> Dict[str, Any]:
    """Coerce numpy scalars / NaN to Python-native types psycopg2 can adapt."""
    clean: Dict[str, Any] = {}
    for k, v in row.items():
        if v is None:
            clean[k] = None
        elif isinstance(v, bool):  # keep plain bool as-is (must precede numeric checks)
            clean[k] = v
        elif hasattr(v, "item") and not isinstance(v, (str, bytes)):
            # numpy scalar -> native Python
            try:
                clean[k] = v.item()
            except Exception:  # noqa: BLE001
                clean[k] = v
        else:
            clean[k] = v
        # normalise NaN -> None
        if isinstance(clean[k], float) and pd.isna(clean[k]):
            clean[k] = None
    return clean


def start_run(run_id, tickers: List[str]) -> None:
    with connect() as conn:
        conn.execute(
            text("""INSERT INTO pa.etl_run (run_id, status, tickers)
                    VALUES (:run_id, 'running', :tickers)"""),
            {"run_id": str(run_id), "tickers": tickers},
        )


def finish_run(run_id, status: str, error: str | None = None) -> None:
    with connect() as conn:
        conn.execute(
            text("""UPDATE pa.etl_run
                       SET status = :status,
                           finished_at = NOW(),
                           error = :error
                     WHERE run_id = :run_id"""),
            {"run_id": str(run_id), "status": status, "error": error},
        )


def wait_for_db(retries: int = 30, delay_seconds: float = 2.0) -> None:
    import time
    last_err: Exception | None = None
    for _ in range(retries):
        try:
            with connect() as conn:
                conn.execute(text("SELECT 1"))
            return
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            time.sleep(delay_seconds)
    raise RuntimeError(f"Database not reachable: {last_err}")
