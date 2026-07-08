"""ETL orchestrator: runs on schedule + on startup."""
from __future__ import annotations

import logging
import signal
import sys
import time
from uuid import uuid4

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

import db
import dq
import transform
from config import settings
from extract import fetch_ticker

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("etl")


def process_ticker(ticker: str, run_id) -> list[dict]:
    """Full pipeline for one ticker. Returns DQ rows for persistence."""
    try:
        bundle = fetch_ticker(ticker, price_period=settings.price_history_period)
    except Exception as exc:  # noqa: BLE001
        log.error("Extract failed for %s: %s", ticker, exc)
        return [dq.DQCheck(
            check_name="extract_failed",
            severity="error",
            passed=False,
            observed=str(exc)[:200],
            expected="successful yfinance fetch",
            ticker=ticker,
        ).as_row(run_id)]

    meta        = transform.build_ticker_meta(bundle)
    snapshot    = transform.build_market_snapshot(bundle)
    prices_df   = transform.build_prices(bundle)
    annual_rows = transform.build_annual_financials(bundle)
    kpi_rows    = transform.compute_kpis(annual_rows, snapshot)

    # Persist
    db.upsert_ticker(meta)
    db.upsert_market_snapshot(snapshot)
    db.upsert_prices(prices_df)
    db.upsert_financials(annual_rows)
    db.upsert_kpis(kpi_rows)

    # DQ
    checks = dq.run_ticker_checks(ticker, meta, snapshot, prices_df, annual_rows, kpi_rows)
    dq_rows = [c.as_row(run_id) for c in checks]

    failures = [c for c in checks if not c.passed and c.severity == "error"]
    if failures:
        log.warning("%s: %d DQ error(s)", ticker, len(failures))
    return dq_rows


def run_once() -> None:
    run_id = uuid4()
    tickers = settings.tickers
    log.info("=== ETL run %s starting for %d tickers ===", run_id, len(tickers))
    db.start_run(run_id, tickers)
    try:
        all_dq: list[dict] = []
        for idx, t in enumerate(tickers):
            if idx > 0 and settings.yf_request_delay_sec > 0:
                time.sleep(settings.yf_request_delay_sec)
            all_dq.extend(process_ticker(t, run_id))
        db.insert_dq_results(all_dq)
        db.finish_run(run_id, "success")
        log.info("=== ETL run %s complete: %d DQ records ===", run_id, len(all_dq))
    except Exception as exc:  # noqa: BLE001
        log.exception("ETL run failed")
        db.finish_run(run_id, "failed", error=str(exc)[:500])


def _cron_trigger(expr: str) -> CronTrigger:
    parts = expr.split()
    if len(parts) != 5:
        raise ValueError(f"REFRESH_CRON must have 5 fields, got: {expr!r}")
    minute, hour, day, month, day_of_week = parts
    return CronTrigger(
        minute=minute, hour=hour, day=day, month=month, day_of_week=day_of_week
    )


def main() -> None:
    log.info("Waiting for database ...")
    db.wait_for_db()
    log.info("Database ready.")

    if settings.run_on_startup:
        log.info("RUN_ON_STARTUP=true; running initial ETL now.")
        run_once()

    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(run_once, _cron_trigger(settings.refresh_cron), id="etl_refresh")
    log.info("Scheduler started with cron '%s' (UTC).", settings.refresh_cron)

    def _shutdown(signum, frame):  # noqa: ARG001
        log.info("Shutdown signal received.")
        scheduler.shutdown(wait=False)
        sys.exit(0)

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    scheduler.start()


if __name__ == "__main__":
    main()
