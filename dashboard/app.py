"""Portfolio Analytics — Streamlit dashboard."""
from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Portfolio Analytics", layout="wide")


# ---------------------------------------------------------------------------
# API helpers
# ---------------------------------------------------------------------------
@st.cache_data(ttl=120)
def api_get(path: str, **params) -> Any:
    r = requests.get(f"{API_URL}{path}", params=params, timeout=30)
    r.raise_for_status()
    return r.json()


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------
def fmt_pct(v):
    if v is None or pd.isna(v):
        return "—"
    return f"{v * 100:.2f}%"

def fmt_num(v, dp: int = 2):
    if v is None or pd.isna(v):
        return "—"
    return f"{v:,.{dp}f}"

def fmt_big(v):
    if v is None or pd.isna(v):
        return "—"
    for unit, cutoff in [("T", 1e12), ("B", 1e9), ("M", 1e6), ("K", 1e3)]:
        if abs(v) >= cutoff:
            return f"{v / cutoff:,.2f}{unit}"
    return f"{v:,.0f}"


# KPIs whose value is a fraction (needs *100 for display)
PCT_KPIS = {
    "revenue_growth_yoy", "gross_profit_margin", "operating_margin",
    "net_profit_margin", "ebitda_margin", "roe", "roa", "roic",
    "dividend_yield", "dividend_payout_ratio", "capex_to_revenue",
}
# KPIs displayed as dollar/currency amounts
CURRENCY_KPIS = {"free_cash_flow", "operating_cash_flow", "eva"}
# Everything else is a plain ratio


KPI_LABELS = {
    "revenue_growth_yoy":    "Revenue Growth (YoY)",
    "gross_profit_margin":   "Gross Profit Margin",
    "operating_margin":      "Operating Margin",
    "net_profit_margin":     "Net Profit Margin",
    "ebitda_margin":         "EBITDA Margin",
    "eps":                   "EPS",
    "pe_ratio":              "P/E Ratio",
    "pb_ratio":              "P/B Ratio",
    "debt_to_equity":        "Debt / Equity",
    "roe":                   "Return on Equity",
    "roa":                   "Return on Assets",
    "roic":                  "Return on Invested Capital",
    "current_ratio":         "Current Ratio",
    "free_cash_flow":        "Free Cash Flow",
    "operating_cash_flow":   "Operating Cash Flow",
    "dividend_yield":        "Dividend Yield",
    "dividend_payout_ratio": "Dividend Payout Ratio",
    "interest_coverage":     "Interest Coverage",
    "cash_conversion_cycle": "Cash Conversion Cycle (days)",
    "dio":                   "Days Inventory Outstanding",
    "dso":                   "Days Sales Outstanding",
    "dpo":                   "Days Payable Outstanding",
    "book_value_per_share":  "Book Value / Share",
    "dscr":                  "Debt Service Coverage (~EBITDA/Interest)",
    "eva":                   "Economic Value Added (approx)",
    "inventory_turnover":    "Inventory Turnover",
    "capex_to_revenue":      "CapEx / Revenue",
}


def format_kpi_value(kpi: str, value) -> str:
    if value is None or pd.isna(value):
        return "—"
    if kpi in PCT_KPIS:
        return fmt_pct(value)
    if kpi in CURRENCY_KPIS:
        return fmt_big(value)
    return fmt_num(value)


def check_benchmark(kpi: str, value, bench: Optional[Dict[str, Any]]) -> str:
    """Return an emoji marker comparing value to benchmark."""
    if value is None or bench is None:
        return "⚪"
    lo, hi, direction = bench.get("min_value"), bench.get("max_value"), bench.get("direction")
    if direction == "range" and lo is not None and hi is not None:
        return "🟢" if lo <= value <= hi else "🔴"
    if direction == "lower_better" and hi is not None:
        return "🟢" if value <= hi else "🔴"
    if direction == "higher_better" and lo is not None:
        return "🟢" if value >= lo else "🔴"
    return "⚪"


# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------
st.sidebar.title("📈 Portfolio Analytics")
page = st.sidebar.radio("Navigate", ["Portfolio Overview", "Ticker Detail", "Data Quality", "ETL Runs"])

try:
    api_get("/health")
    st.sidebar.success(f"API online\n{API_URL}")
except Exception as exc:  # noqa: BLE001
    st.sidebar.error(f"API unreachable: {exc}")
    st.stop()


# ===========================================================================
# Page: Portfolio Overview
# ===========================================================================
if page == "Portfolio Overview":
    st.title("Portfolio Overview")

    kpi_rows = api_get("/kpis")
    if not kpi_rows:
        st.info("No KPI data yet — wait for the ETL to complete its first run.")
        st.stop()
    df = pd.DataFrame(kpi_rows)

    st.subheader("Portfolio snapshot")
    st.metric("Tickers loaded", len(df))
    c1, c2, c3 = st.columns(3)
    c1.metric("Avg Net Margin",  fmt_pct(df["net_profit_margin"].mean()))
    c2.metric("Avg ROE",         fmt_pct(df["roe"].mean()))
    c3.metric("Avg D/E",         fmt_num(df["debt_to_equity"].mean()))

    st.subheader("Latest KPIs by ticker")
    show_cols = [
        "ticker", "name", "sector_bucket", "fiscal_year",
        "revenue_growth_yoy", "gross_profit_margin", "operating_margin",
        "net_profit_margin", "roe", "roa", "roic", "current_ratio",
        "debt_to_equity", "pe_ratio", "pb_ratio", "dividend_yield",
        "free_cash_flow",
    ]
    display = df[[c for c in show_cols if c in df.columns]].copy()

    # pretty-format numeric columns
    for c in display.columns:
        if c in PCT_KPIS:
            display[c] = display[c].apply(fmt_pct)
        elif c in CURRENCY_KPIS:
            display[c] = display[c].apply(fmt_big)
        elif c not in ("ticker", "name", "sector_bucket", "fiscal_year"):
            display[c] = display[c].apply(lambda v: fmt_num(v))
    st.dataframe(display, use_container_width=True, hide_index=True)

    st.subheader("Cross-ticker comparison")
    metric = st.selectbox(
        "Metric",
        [c for c in KPI_LABELS if c in df.columns and df[c].notna().any()],
        format_func=lambda k: KPI_LABELS.get(k, k),
    )
    if metric:
        chart_df = df[["ticker", metric]].dropna().sort_values(metric, ascending=False)
        fig = px.bar(chart_df, x="ticker", y=metric, title=KPI_LABELS[metric])
        st.plotly_chart(fig, use_container_width=True)


# ===========================================================================
# Page: Ticker Detail
# ===========================================================================
elif page == "Ticker Detail":
    st.title("Ticker Detail")
    tickers = api_get("/tickers")
    if not tickers:
        st.info("No tickers loaded yet.")
        st.stop()

    labels = {t["ticker"]: f"{t['ticker']} — {t['name'] or ''}" for t in tickers}
    ticker = st.selectbox("Ticker", list(labels.keys()), format_func=lambda x: labels[x])

    detail = api_get(f"/tickers/{ticker}")
    meta = detail["ticker"]
    snap = detail["snapshot"] or {}

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Price",         fmt_num(snap.get("price")))
    c2.metric("Market Cap",    fmt_big(snap.get("market_cap")))
    c3.metric("Trailing P/E",  fmt_num(snap.get("trailing_pe")))
    c4.metric("Dividend Yield", fmt_pct(snap.get("dividend_yield")))

    st.caption(
        f"**{meta.get('name')}** — {meta.get('sector') or '—'} / {meta.get('industry') or '—'}"
        f" • Sector bucket: **{meta.get('sector_bucket') or 'unclassified'}**"
        f" • {meta.get('exchange') or ''} • {meta.get('currency') or ''}"
    )

    # ---- Price chart ----
    st.subheader("Price history")
    prices = api_get(f"/prices/{ticker}")
    if prices:
        pdf = pd.DataFrame(prices).sort_values("date")
        pdf["date"] = pd.to_datetime(pdf["date"])
        fig = go.Figure(data=[go.Candlestick(
            x=pdf["date"], open=pdf["open"], high=pdf["high"],
            low=pdf["low"],  close=pdf["close"],
        )])
        fig.update_layout(xaxis_rangeslider_visible=False, height=450)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No price history.")

    # ---- KPIs vs benchmarks ----
    st.subheader("Investment checklist — latest fiscal year")
    kpis = api_get(f"/kpis/{ticker}")
    if not kpis:
        st.warning("No KPIs computed for this ticker yet.")
    else:
        latest = kpis[0]
        bench_rows = api_get("/benchmarks", sector_bucket=meta.get("sector_bucket")) if meta.get("sector_bucket") else []
        bench_map = {b["kpi"]: b for b in bench_rows}

        rows = []
        for kpi_key, label in KPI_LABELS.items():
            v = latest.get(kpi_key)
            b = bench_map.get(kpi_key)
            rows.append({
                "KPI":       label,
                "Value":     format_kpi_value(kpi_key, v),
                "Target":    b.get("note") if b else "—",
                "Status":    check_benchmark(kpi_key, v, b),
            })
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

        # ---- Historical KPI trend ----
        st.subheader("KPI trend")
        trend_metric = st.selectbox(
            "Metric",
            [k for k in KPI_LABELS if k in latest and any(row.get(k) is not None for row in kpis)],
            format_func=lambda k: KPI_LABELS[k],
            key="trend_metric",
        )
        if trend_metric:
            hist = pd.DataFrame(kpis).sort_values("fiscal_year")[["fiscal_year", trend_metric]].dropna()
            if not hist.empty:
                fig = px.line(hist, x="fiscal_year", y=trend_metric,
                              markers=True, title=KPI_LABELS[trend_metric])
                st.plotly_chart(fig, use_container_width=True)

    # ---- Raw financials ----
    with st.expander("Raw annual financials"):
        fin = api_get(f"/financials/{ticker}")
        if fin:
            st.dataframe(pd.DataFrame(fin), use_container_width=True, hide_index=True)


# ===========================================================================
# Page: Data Quality
# ===========================================================================
elif page == "Data Quality":
    st.title("Data Quality — last successful run")

    summary = api_get("/dq/summary")
    if summary:
        sdf = pd.DataFrame(summary)
        cols = st.columns(len(sdf))
        for i, row in sdf.iterrows():
            cols[i].metric(
                f"{row['severity'].upper()}",
                f"{int(row['passed'])} / {int(row['total'])} passed",
                delta=f"{int(row['failed'])} failed",
                delta_color="inverse",
            )
    else:
        st.info("No DQ results yet.")
        st.stop()

    st.subheader("All checks")
    dqrows = api_get("/dq/latest")
    if dqrows:
        d = pd.DataFrame(dqrows)
        sev = st.multiselect("Severity filter", sorted(d["severity"].unique()),
                             default=sorted(d["severity"].unique()))
        status = st.radio("Status", ["all", "failed only", "passed only"], horizontal=True)
        f = d[d["severity"].isin(sev)]
        if status == "failed only":
            f = f[~f["passed"]]
        elif status == "passed only":
            f = f[f["passed"]]
        st.dataframe(
            f[["ticker", "check_name", "severity", "passed", "observed", "expected", "message"]],
            use_container_width=True, hide_index=True,
        )


# ===========================================================================
# Page: ETL Runs
# ===========================================================================
elif page == "ETL Runs":
    st.title("ETL Runs")
    runs = api_get("/runs", limit=50)
    if not runs:
        st.info("No runs recorded yet.")
    else:
        st.dataframe(pd.DataFrame(runs), use_container_width=True, hide_index=True)
