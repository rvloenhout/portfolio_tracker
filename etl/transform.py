"""Transform yfinance frames into normalized annual financials, snapshot, and KPIs."""
from __future__ import annotations

import logging
import math
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from extract import TickerBundle
from sectors import classify

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# yfinance uses different row labels across ticker types. We match by a list
# of possible labels (case-insensitive, whitespace-tolerant).
# ---------------------------------------------------------------------------
INCOME_MAP = {
    "total_revenue":     ["Total Revenue", "Revenue", "TotalRevenue"],
    "gross_profit":      ["Gross Profit", "GrossProfit"],
    "cost_of_revenue":   ["Cost Of Revenue", "Cost of Revenue", "CostOfRevenue", "Reconciled Cost Of Revenue"],
    "operating_income":  ["Operating Income", "OperatingIncome", "Total Operating Income As Reported"],
    "ebit":              ["EBIT", "Ebit", "Operating Income"],
    "ebitda":            ["EBITDA", "Normalized EBITDA"],
    "interest_expense":  ["Interest Expense", "InterestExpense", "Net Interest Income Expense"],
    "net_income":        ["Net Income", "NetIncome", "Net Income Common Stockholders", "Net Income From Continuing Operation Net Minority Interest"],
}

BALANCE_MAP = {
    "total_assets":        ["Total Assets", "TotalAssets"],
    "total_liabilities":   ["Total Liabilities Net Minority Interest", "Total Liab", "TotalLiab"],
    "total_equity":        ["Total Equity Gross Minority Interest", "Total Stockholder Equity", "Stockholders Equity", "Common Stock Equity"],
    "total_debt":          ["Total Debt", "TotalDebt"],
    "current_assets":      ["Current Assets", "Total Current Assets"],
    "current_liabilities": ["Current Liabilities", "Total Current Liabilities"],
    "cash":                ["Cash And Cash Equivalents", "Cash", "Cash Cash Equivalents And Short Term Investments"],
    "inventory":           ["Inventory"],
    "receivables":         ["Accounts Receivable", "Receivables", "Net Receivables"],
    "payables":            ["Accounts Payable", "Payables"],
    "invested_capital":    ["Invested Capital"],
    "shares_outstanding":  ["Share Issued", "Ordinary Shares Number", "Common Stock Equity"],  # last is a poor fallback
}

CASHFLOW_MAP = {
    "operating_cash_flow": ["Operating Cash Flow", "Total Cash From Operating Activities", "Cash Flow From Continuing Operating Activities"],
    "capex":               ["Capital Expenditure", "Capital Expenditures"],
    "free_cash_flow":      ["Free Cash Flow"],
    "dividends_paid":      ["Cash Dividends Paid", "Common Stock Dividend Paid", "Dividends Paid"],
}


def _pick(df: pd.DataFrame, labels: List[str], column) -> Optional[float]:
    if df is None or df.empty:
        return None
    idx_lower = {str(i).strip().lower(): i for i in df.index}
    for lab in labels:
        key = lab.strip().lower()
        if key in idx_lower:
            try:
                val = df.loc[idx_lower[key], column]
            except KeyError:
                continue
            if pd.isna(val):
                continue
            try:
                return float(val)
            except (TypeError, ValueError):
                continue
    return None


def _safe_div(num: Optional[float], den: Optional[float]) -> Optional[float]:
    if num is None or den is None:
        return None
    if den == 0 or (isinstance(den, float) and math.isclose(den, 0.0)):
        return None
    try:
        return float(num) / float(den)
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def _abs(x: Optional[float]) -> Optional[float]:
    return None if x is None else abs(x)


# ---------------------------------------------------------------------------
# Public transforms
# ---------------------------------------------------------------------------
def build_ticker_meta(bundle: TickerBundle) -> Dict[str, Any]:
    info = bundle.info
    sector = info.get("sector")
    industry = info.get("industry")
    return {
        "ticker":        bundle.ticker,
        "name":          info.get("longName") or info.get("shortName"),
        "exchange":      info.get("exchange"),
        "currency":      info.get("financialCurrency") or info.get("currency"),
        "country":       info.get("country"),
        "sector":        sector,
        "industry":      industry,
        "sector_bucket": classify(sector, industry),
        "website":       info.get("website"),
    }


def build_market_snapshot(bundle: TickerBundle) -> Dict[str, Any]:
    info = bundle.info
    return {
        "ticker":              bundle.ticker,
        "price":               info.get("currentPrice") or info.get("regularMarketPrice"),
        "market_cap":          info.get("marketCap"),
        "trailing_pe":         info.get("trailingPE"),
        "forward_pe":          info.get("forwardPE"),
        "price_to_book":       info.get("priceToBook"),
        "trailing_eps":        info.get("trailingEps"),
        "forward_eps":         info.get("forwardEps"),
        "dividend_yield":      info.get("dividendYield"),
        "payout_ratio":        info.get("payoutRatio"),
        "beta":                info.get("beta"),
        "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
        "fifty_two_week_low":  info.get("fiftyTwoWeekLow"),
    }


def build_prices(bundle: TickerBundle) -> pd.DataFrame:
    df = bundle.prices
    if df is None or df.empty:
        return pd.DataFrame()
    df = df.reset_index().rename(columns={
        "Date":      "date",
        "Open":      "open",
        "High":      "high",
        "Low":       "low",
        "Close":     "close",
        "Adj Close": "adj_close",
        "Volume":    "volume",
    })
    df["ticker"] = bundle.ticker
    df["date"] = pd.to_datetime(df["date"]).dt.date
    keep = ["ticker", "date", "open", "high", "low", "close", "adj_close", "volume"]
    for c in keep:
        if c not in df.columns:
            df[c] = None
    return df[keep]


def build_annual_financials(bundle: TickerBundle) -> List[Dict[str, Any]]:
    """Return list of dict rows, one per fiscal year present across statements."""
    columns = set()
    for df in (bundle.income_stmt, bundle.balance_sheet, bundle.cashflow):
        if df is not None and not df.empty:
            columns.update(df.columns)

    rows: List[Dict[str, Any]] = []
    for col in sorted(columns, reverse=True):
        try:
            period_end = pd.to_datetime(col).date()
        except Exception:  # noqa: BLE001
            continue
        row = {
            "ticker":      bundle.ticker,
            "fiscal_year": period_end.year,
            "period_end":  period_end,
        }
        for key, labels in INCOME_MAP.items():
            row[key] = _pick(bundle.income_stmt, labels, col)
        for key, labels in BALANCE_MAP.items():
            row[key] = _pick(bundle.balance_sheet, labels, col)
        for key, labels in CASHFLOW_MAP.items():
            row[key] = _pick(bundle.cashflow, labels, col)

        # Derive free cash flow if missing
        if row.get("free_cash_flow") is None and row.get("operating_cash_flow") is not None:
            capex = row.get("capex") or 0.0
            # capex is normally reported negative; add it (so subtract magnitude)
            row["free_cash_flow"] = float(row["operating_cash_flow"]) + float(capex)

        # Shares outstanding fallback from info
        if row.get("shares_outstanding") in (None, 0):
            row["shares_outstanding"] = bundle.info.get("sharesOutstanding")

        rows.append(row)
    return rows


# ---------------------------------------------------------------------------
# KPI calculation
# ---------------------------------------------------------------------------
def compute_kpis(
    annual_rows: List[Dict[str, Any]],
    snapshot: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Compute KPI rows. `annual_rows` is expected sorted DESC by year."""
    if not annual_rows:
        return []

    # sort ASC for easy YoY lookups
    rows = sorted(annual_rows, key=lambda r: r["fiscal_year"])
    kpi_rows: List[Dict[str, Any]] = []

    price = snapshot.get("price")

    for i, r in enumerate(rows):
        prev = rows[i - 1] if i > 0 else None

        revenue    = r.get("total_revenue")
        gross      = r.get("gross_profit")
        op_income  = r.get("operating_income") or r.get("ebit")
        ebit       = r.get("ebit") or op_income
        ebitda     = r.get("ebitda")
        net_income = r.get("net_income")
        interest   = _abs(r.get("interest_expense"))
        assets     = r.get("total_assets")
        equity     = r.get("total_equity")
        debt       = r.get("total_debt")
        curr_a     = r.get("current_assets")
        curr_l     = r.get("current_liabilities")
        inv        = r.get("inventory")
        recv       = r.get("receivables")
        pay        = r.get("payables")
        cogs       = r.get("cost_of_revenue")
        ocf        = r.get("operating_cash_flow")
        capex      = _abs(r.get("capex"))
        fcf        = r.get("free_cash_flow")
        divs_paid  = _abs(r.get("dividends_paid"))
        shares     = r.get("shares_outstanding")
        inv_cap    = r.get("invested_capital") or (
            (debt or 0) + (equity or 0) if (debt is not None or equity is not None) else None
        )

        eps = _safe_div(net_income, shares) if shares else snapshot.get("trailing_eps")
        book_value_per_share = _safe_div(equity, shares)

        # Effective tax approximation for NOPAT (use 25% if no data)
        tax_rate_default = 0.25
        nopat = None
        if ebit is not None:
            nopat = ebit * (1 - tax_rate_default)

        # Cash Conversion Cycle: DIO + DSO - DPO (days)
        dio = _safe_div(inv, cogs)
        dio = dio * 365 if dio is not None else None
        dso = _safe_div(recv, revenue)
        dso = dso * 365 if dso is not None else None
        dpo = _safe_div(pay, cogs)
        dpo = dpo * 365 if dpo is not None else None
        ccc = None
        if dio is not None and dso is not None and dpo is not None:
            ccc = dio + dso - dpo

        # Debt Service Coverage Ratio ~ EBITDA / (interest + short-term debt approximation)
        # Without a real debt service figure, use interest expense as a proxy floor.
        dscr = _safe_div(ebitda, interest) if (ebitda and interest) else None

        # EVA ~ NOPAT - (invested_capital * WACC); use WACC = 8% as default
        wacc_default = 0.08
        eva = None
        if nopat is not None and inv_cap is not None:
            eva = nopat - (inv_cap * wacc_default)

        # Price-to-book from snapshot (latest year only realistically)
        pb_ratio = snapshot.get("price_to_book") if i == len(rows) - 1 else None
        pe_ratio = snapshot.get("trailing_pe")   if i == len(rows) - 1 else None
        div_yield = snapshot.get("dividend_yield") if i == len(rows) - 1 else None

        kpi = {
            "ticker":                r["ticker"],
            "fiscal_year":           r["fiscal_year"],
            "revenue_growth_yoy":    _safe_div((revenue - prev["total_revenue"]) if (prev and revenue is not None and prev.get("total_revenue")) else None,
                                               prev["total_revenue"] if prev and prev.get("total_revenue") else None),
            "gross_profit_margin":   _safe_div(gross, revenue),
            "operating_margin":      _safe_div(op_income, revenue),
            "net_profit_margin":     _safe_div(net_income, revenue),
            "ebitda_margin":         _safe_div(ebitda, revenue),
            "eps":                   eps,
            "pe_ratio":              pe_ratio,
            "pb_ratio":              pb_ratio,
            "debt_to_equity":        _safe_div(debt, equity),
            "roe":                   _safe_div(net_income, equity),
            "roa":                   _safe_div(net_income, assets),
            "roic":                  _safe_div(nopat, inv_cap),
            "current_ratio":         _safe_div(curr_a, curr_l),
            "free_cash_flow":        fcf,
            "operating_cash_flow":   ocf,
            "dividend_yield":        div_yield,
            "dividend_payout_ratio": _safe_div(divs_paid, net_income),
            "interest_coverage":     _safe_div(ebit, interest),
            "cash_conversion_cycle": ccc,
            "dio":                   dio,
            "dso":                   dso,
            "dpo":                   dpo,
            "book_value_per_share":  book_value_per_share,
            "dscr":                  dscr,
            "eva":                   eva,
            "inventory_turnover":    _safe_div(cogs, inv),
            "capex_to_revenue":      _safe_div(capex, revenue),
        }

        # Sanitize NaN / inf → None (Postgres NUMERIC won't accept them)
        for k, v in list(kpi.items()):
            if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
                kpi[k] = None

        kpi_rows.append(kpi)

    return kpi_rows
