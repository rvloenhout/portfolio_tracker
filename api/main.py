"""FastAPI backend for Portfolio Analytics."""
from __future__ import annotations

import math
import os
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text

DB_URL = (
    f"postgresql+psycopg2://{os.getenv('DB_USER','portfolio')}:{os.getenv('DB_PASSWORD','portfolio')}"
    f"@{os.getenv('DB_HOST','localhost')}:{os.getenv('DB_PORT','5432')}/{os.getenv('DB_NAME','portfolio')}"
)
engine = create_engine(DB_URL, pool_pre_ping=True, future=True)

app = FastAPI(title="Portfolio Analytics API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _jsonable(v: Any) -> Any:
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, str)):
        return v
    if isinstance(v, float):
        return None if math.isnan(v) or math.isinf(v) else v
    if isinstance(v, Decimal):
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else f
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, UUID):
        return str(v)
    if isinstance(v, (list, tuple)):
        return [_jsonable(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _jsonable(val) for k, val in v.items()}
    return str(v)


def q(sql: str, **params) -> List[Dict[str, Any]]:
    with engine.begin() as conn:
        rows = conn.execute(text(sql), params).mappings().all()
    return [{k: _jsonable(v) for k, v in r.items()} for r in rows]


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------
@app.get("/health")
def health() -> Dict[str, str]:
    try:
        with engine.begin() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok"}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=f"db unavailable: {exc}")


# ---------------------------------------------------------------------------
# Tickers
# ---------------------------------------------------------------------------
@app.get("/tickers")
def list_tickers():
    return q("""
        SELECT ticker, name, exchange, currency, country, sector, industry, sector_bucket
          FROM pa.ticker
         ORDER BY ticker
    """)


@app.get("/tickers/{ticker}")
def ticker_detail(ticker: str):
    rows = q("SELECT * FROM pa.ticker WHERE ticker = :t", t=ticker)
    if not rows:
        raise HTTPException(404, "ticker not found")
    snap = q("SELECT * FROM pa.market_snapshot WHERE ticker = :t", t=ticker)
    return {"ticker": rows[0], "snapshot": snap[0] if snap else None}


# ---------------------------------------------------------------------------
# Prices
# ---------------------------------------------------------------------------
@app.get("/prices/{ticker}")
def prices(ticker: str, limit: int = 1825):
    return q("""
        SELECT date, open, high, low, close, adj_close, volume
          FROM pa.price_daily
         WHERE ticker = :t
         ORDER BY date DESC
         LIMIT :lim
    """, t=ticker, lim=limit)


# ---------------------------------------------------------------------------
# Financials & KPIs
# ---------------------------------------------------------------------------
@app.get("/financials/{ticker}")
def financials(ticker: str):
    return q("""
        SELECT *
          FROM pa.financials_annual
         WHERE ticker = :t
         ORDER BY fiscal_year DESC
    """, t=ticker)


@app.get("/kpis/{ticker}")
def kpis(ticker: str):
    return q("""
        SELECT *
          FROM pa.kpi_annual
         WHERE ticker = :t
         ORDER BY fiscal_year DESC
    """, t=ticker)


@app.get("/kpis")
def all_latest_kpis():
    """Latest KPI row per ticker joined with sector bucket."""
    return q("""
        WITH latest AS (
            SELECT DISTINCT ON (ticker) *
              FROM pa.kpi_annual
             ORDER BY ticker, fiscal_year DESC
        )
        SELECT l.*, t.name, t.sector, t.industry, t.sector_bucket, t.currency
          FROM latest l
          JOIN pa.ticker t USING (ticker)
         ORDER BY t.ticker
    """)


# ---------------------------------------------------------------------------
# Sector benchmarks
# ---------------------------------------------------------------------------
@app.get("/benchmarks")
def benchmarks(sector_bucket: Optional[str] = None):
    if sector_bucket:
        return q("SELECT * FROM pa.sector_benchmark WHERE sector_bucket = :s ORDER BY kpi",
                 s=sector_bucket)
    return q("SELECT * FROM pa.sector_benchmark ORDER BY sector_bucket, kpi")


# ---------------------------------------------------------------------------
# Data quality
# ---------------------------------------------------------------------------
@app.get("/dq/latest")
def dq_latest():
    return q("""
        WITH last_run AS (
            SELECT run_id FROM pa.etl_run
             WHERE status = 'success'
             ORDER BY finished_at DESC NULLS LAST
             LIMIT 1
        )
        SELECT r.*
          FROM pa.dq_result r
          JOIN last_run lr USING (run_id)
         ORDER BY r.severity DESC, r.ticker, r.check_name
    """)


@app.get("/dq/summary")
def dq_summary():
    return q("""
        WITH last_run AS (
            SELECT run_id FROM pa.etl_run
             WHERE status = 'success'
             ORDER BY finished_at DESC NULLS LAST
             LIMIT 1
        )
        SELECT severity,
               SUM(CASE WHEN passed THEN 1 ELSE 0 END)     AS passed,
               SUM(CASE WHEN NOT passed THEN 1 ELSE 0 END) AS failed,
               COUNT(*)                                    AS total
          FROM pa.dq_result r
          JOIN last_run lr USING (run_id)
         GROUP BY severity
         ORDER BY severity
    """)


@app.get("/runs")
def runs(limit: int = 20):
    return q("""
        SELECT run_id, started_at, finished_at, status, tickers, error
          FROM pa.etl_run
         ORDER BY started_at DESC
         LIMIT :lim
    """, lim=limit)
