-- Portfolio Analytics schema
CREATE SCHEMA IF NOT EXISTS pa;

-- Ticker master
CREATE TABLE IF NOT EXISTS pa.ticker (
    ticker          TEXT PRIMARY KEY,
    name            TEXT,
    exchange        TEXT,
    currency        TEXT,
    country         TEXT,
    sector          TEXT,
    industry        TEXT,
    sector_bucket   TEXT,           -- normalized to one of the benchmark buckets
    website         TEXT,
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Daily price history
CREATE TABLE IF NOT EXISTS pa.price_daily (
    ticker      TEXT NOT NULL REFERENCES pa.ticker(ticker) ON DELETE CASCADE,
    date        DATE NOT NULL,
    open        NUMERIC,
    high        NUMERIC,
    low         NUMERIC,
    close       NUMERIC,
    adj_close   NUMERIC,
    volume      BIGINT,
    PRIMARY KEY (ticker, date)
);
CREATE INDEX IF NOT EXISTS ix_price_daily_date ON pa.price_daily(date);

-- Annual financial statements (raw, as reported)
CREATE TABLE IF NOT EXISTS pa.financials_annual (
    ticker              TEXT NOT NULL REFERENCES pa.ticker(ticker) ON DELETE CASCADE,
    fiscal_year         INT  NOT NULL,
    period_end          DATE,
    -- Income statement
    total_revenue       NUMERIC,
    gross_profit        NUMERIC,
    operating_income    NUMERIC,
    ebit                NUMERIC,
    ebitda              NUMERIC,
    interest_expense    NUMERIC,
    net_income          NUMERIC,
    cost_of_revenue     NUMERIC,
    -- Balance sheet
    total_assets        NUMERIC,
    total_liabilities   NUMERIC,
    total_equity        NUMERIC,
    total_debt          NUMERIC,
    current_assets      NUMERIC,
    current_liabilities NUMERIC,
    cash                NUMERIC,
    inventory           NUMERIC,
    receivables         NUMERIC,
    payables            NUMERIC,
    invested_capital    NUMERIC,
    shares_outstanding  NUMERIC,
    -- Cash flow
    operating_cash_flow NUMERIC,
    capex               NUMERIC,
    free_cash_flow      NUMERIC,
    dividends_paid      NUMERIC,
    -- meta
    ingested_at         TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (ticker, fiscal_year)
);

-- Latest market snapshot (P/E, P/B, market cap, dividend yield, etc.)
CREATE TABLE IF NOT EXISTS pa.market_snapshot (
    ticker              TEXT PRIMARY KEY REFERENCES pa.ticker(ticker) ON DELETE CASCADE,
    price               NUMERIC,
    market_cap          NUMERIC,
    trailing_pe         NUMERIC,
    forward_pe          NUMERIC,
    price_to_book       NUMERIC,
    trailing_eps        NUMERIC,
    forward_eps         NUMERIC,
    dividend_yield      NUMERIC,
    payout_ratio        NUMERIC,
    beta                NUMERIC,
    fifty_two_week_high NUMERIC,
    fifty_two_week_low  NUMERIC,
    snapshot_at         TIMESTAMPTZ DEFAULT NOW()
);

-- Computed KPIs per ticker per fiscal year
CREATE TABLE IF NOT EXISTS pa.kpi_annual (
    ticker                          TEXT NOT NULL REFERENCES pa.ticker(ticker) ON DELETE CASCADE,
    fiscal_year                     INT  NOT NULL,
    revenue_growth_yoy              NUMERIC,
    gross_profit_margin             NUMERIC,
    operating_margin                NUMERIC,
    net_profit_margin               NUMERIC,
    ebitda_margin                   NUMERIC,
    eps                             NUMERIC,
    pe_ratio                        NUMERIC,
    pb_ratio                        NUMERIC,
    debt_to_equity                  NUMERIC,
    roe                             NUMERIC,
    roa                             NUMERIC,
    roic                            NUMERIC,
    current_ratio                   NUMERIC,
    free_cash_flow                  NUMERIC,
    operating_cash_flow             NUMERIC,
    dividend_yield                  NUMERIC,
    dividend_payout_ratio           NUMERIC,
    interest_coverage               NUMERIC,
    cash_conversion_cycle           NUMERIC,
    dio                             NUMERIC,
    dso                             NUMERIC,
    dpo                             NUMERIC,
    book_value_per_share            NUMERIC,
    dscr                            NUMERIC,
    eva                             NUMERIC,
    inventory_turnover              NUMERIC,
    capex_to_revenue                NUMERIC,
    computed_at                     TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (ticker, fiscal_year)
);

-- Sector benchmark table (target ranges from investment checklist)
CREATE TABLE IF NOT EXISTS pa.sector_benchmark (
    sector_bucket   TEXT NOT NULL,
    kpi             TEXT NOT NULL,
    min_value       NUMERIC,
    max_value       NUMERIC,
    unit            TEXT,     -- 'pct', 'ratio', 'x'
    direction       TEXT,     -- 'higher_better' | 'lower_better' | 'range'
    note            TEXT,
    PRIMARY KEY (sector_bucket, kpi)
);

-- Data quality results
CREATE TABLE IF NOT EXISTS pa.dq_result (
    id              BIGSERIAL PRIMARY KEY,
    run_id          UUID NOT NULL,
    ticker          TEXT,
    check_name      TEXT NOT NULL,
    severity        TEXT NOT NULL,   -- 'info' | 'warning' | 'error'
    passed          BOOLEAN NOT NULL,
    observed        TEXT,
    expected        TEXT,
    message         TEXT,
    checked_at      TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_dq_result_run    ON pa.dq_result(run_id);
CREATE INDEX IF NOT EXISTS ix_dq_result_ticker ON pa.dq_result(ticker);
CREATE INDEX IF NOT EXISTS ix_dq_result_time   ON pa.dq_result(checked_at);

-- ETL run log
CREATE TABLE IF NOT EXISTS pa.etl_run (
    run_id      UUID PRIMARY KEY,
    started_at  TIMESTAMPTZ DEFAULT NOW(),
    finished_at TIMESTAMPTZ,
    status      TEXT,           -- 'running' | 'success' | 'failed'
    tickers     TEXT[],
    error       TEXT
);
