"""Data quality checks. Results are persisted to pa.dq_result."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID

import pandas as pd

log = logging.getLogger(__name__)


@dataclass
class DQCheck:
    check_name: str
    severity: str      # 'info' | 'warning' | 'error'
    passed: bool
    observed: Optional[str] = None
    expected: Optional[str] = None
    message: Optional[str] = None
    ticker: Optional[str] = None

    def as_row(self, run_id: UUID) -> Dict[str, Any]:
        return {
            "run_id":     str(run_id),
            "ticker":     self.ticker,
            "check_name": self.check_name,
            "severity":   self.severity,
            "passed":     self.passed,
            "observed":   self.observed,
            "expected":   self.expected,
            "message":    self.message,
        }


def run_ticker_checks(
    ticker: str,
    meta: Dict[str, Any],
    snapshot: Dict[str, Any],
    prices: pd.DataFrame,
    annual_rows: List[Dict[str, Any]],
    kpi_rows: List[Dict[str, Any]],
) -> List[DQCheck]:
    checks: List[DQCheck] = []

    # 1. Ticker resolved (has a name)
    checks.append(DQCheck(
        check_name="ticker_metadata_present",
        severity="error",
        passed=bool(meta.get("name")),
        observed=str(meta.get("name")),
        expected="non-null name",
        ticker=ticker,
    ))

    # 2. Sector classifiable
    checks.append(DQCheck(
        check_name="sector_bucket_classified",
        severity="warning",
        passed=meta.get("sector_bucket") is not None,
        observed=str(meta.get("sector_bucket")),
        expected="one of construction/financial/groceries/telecom/healthcare/energy",
        message="Ticker will fall back to generic checklist targets",
        ticker=ticker,
    ))

    # 3. Price rows present
    checks.append(DQCheck(
        check_name="price_history_present",
        severity="error",
        passed=not prices.empty,
        observed=f"{len(prices)} rows",
        expected=">0 rows",
        ticker=ticker,
    ))

    # 4. Price freshness (within last 7 calendar days)
    if not prices.empty:
        max_date = pd.to_datetime(prices["date"]).max().date()
        cutoff = date.today() - timedelta(days=7)
        checks.append(DQCheck(
            check_name="price_freshness",
            severity="warning",
            passed=max_date >= cutoff,
            observed=str(max_date),
            expected=f">= {cutoff}",
            ticker=ticker,
        ))

        # 5. No duplicate dates
        dup = prices["date"].duplicated().sum()
        checks.append(DQCheck(
            check_name="price_no_duplicate_dates",
            severity="error",
            passed=dup == 0,
            observed=str(int(dup)),
            expected="0",
            ticker=ticker,
        ))

        # 6. No non-positive close prices
        bad_close = int((prices["close"].fillna(0) <= 0).sum())
        checks.append(DQCheck(
            check_name="price_close_positive",
            severity="error",
            passed=bad_close == 0,
            observed=str(bad_close),
            expected="0 non-positive closes",
            ticker=ticker,
        ))

    # 7. Snapshot price present
    checks.append(DQCheck(
        check_name="snapshot_price_present",
        severity="warning",
        passed=snapshot.get("price") is not None,
        observed=str(snapshot.get("price")),
        expected="non-null price",
        ticker=ticker,
    ))

    # 8. At least one annual financial period
    checks.append(DQCheck(
        check_name="annual_financials_present",
        severity="error",
        passed=len(annual_rows) > 0,
        observed=f"{len(annual_rows)} years",
        expected=">=1 year",
        ticker=ticker,
    ))

    # 9. Core financial line items present in latest year
    if annual_rows:
        latest = max(annual_rows, key=lambda r: r["fiscal_year"])
        for field_name in ("total_revenue", "net_income", "total_assets", "total_equity"):
            checks.append(DQCheck(
                check_name=f"latest_{field_name}_present",
                severity="warning",
                passed=latest.get(field_name) is not None,
                observed=str(latest.get(field_name)),
                expected="non-null",
                ticker=ticker,
            ))

    # 10. KPI plausibility - margins in [-1, 1]
    for k in kpi_rows:
        for margin in ("gross_profit_margin", "operating_margin", "net_profit_margin", "ebitda_margin"):
            v = k.get(margin)
            if v is None:
                continue
            plausible = -1.5 <= v <= 1.5
            if not plausible:
                checks.append(DQCheck(
                    check_name=f"kpi_plausibility::{margin}",
                    severity="warning",
                    passed=False,
                    observed=f"{v:.3f}",
                    expected="between -1.5 and 1.5",
                    ticker=ticker,
                    message=f"Suspicious {margin} for FY{k['fiscal_year']}",
                ))

    return checks
