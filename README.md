# Portfolio Analytics — Full-Stack ETL & Dashboard

A 100% open-source, containerized full-stack solution to run an **ETL + KPI + Data-Quality + Dashboard** pipeline on a portfolio of tickers (with first-class support for Dutch stocks such as Heijmans, Ahold, ING, ASML, KPN, Randstad, Philips, Shell).

## Stack

| Layer         | Tech                                         |
| ------------- | -------------------------------------------- |
| Data source   | [yfinance](https://github.com/ranaroussi/yfinance) (Yahoo Finance) |
| Storage       | PostgreSQL 16                                |
| ETL           | Python 3.12 + pandas + SQLAlchemy + APScheduler |
| Data quality  | Custom in-house checks (`pa.dq_result`)      |
| API           | FastAPI + Uvicorn                            |
| Dashboard     | Streamlit + Plotly                           |
| Orchestration | Docker Compose                               |

## Architecture

```mermaid
flowchart LR
    YF[yfinance] --> ETL
    ETL[(ETL service<br/>APScheduler)] --> DB[(PostgreSQL<br/>pa schema)]
    ETL -->|DQ checks| DB
    DB --> API[FastAPI]
    API --> UI[Streamlit dashboard]
```

## Quick start

```powershell
# 1. Copy env template (edit if you want)
Copy-Item .env.example .env

# 2. Build & start everything
docker compose up -d --build

# 3. Watch the initial ETL run
docker compose logs -f etl
```

Then open:

- Dashboard: <http://localhost:8501>
- API docs (Swagger UI): <http://localhost:8000/docs>
- Postgres: `localhost:5432` (user/pass = `portfolio` / `portfolio`)

The ETL runs **once on container startup** (controlled by `RUN_ON_STARTUP=true`) and then on the cron schedule in `REFRESH_CRON` (default `0 6 * * *` UTC).

## Customising the portfolio

Edit `TICKERS` in `.env` (comma-separated Yahoo symbols). Dutch tickers use the `.AS` suffix:

| Ticker      | Company                     |
| ----------- | --------------------------- |
| `HEIJM.AS`  | Heijmans                    |
| `AD.AS`     | Ahold Delhaize              |
| `INGA.AS`   | ING Groep                   |
| `ASML.AS`   | ASML Holding                |
| `SHELL.AS`  | Shell plc                   |
| `PHIA.AS`   | Philips                     |
| `RAND.AS`   | Randstad                    |
| `KPN.AS`    | KPN                         |

Then apply:

```powershell
docker compose up -d --force-recreate etl
```

To trigger an ad-hoc reload without waiting for the schedule:

```powershell
docker compose restart etl
```

## KPIs computed

All of the following are calculated per fiscal year in `pa.kpi_annual`:

**Profitability & returns**
Revenue Growth (YoY), Gross Profit Margin, Operating Margin, Net Profit Margin, EBITDA Margin, ROE, ROA, ROIC, EPS.

**Valuation**
P/E, P/B, Book Value per Share, Dividend Yield.

**Solvency & liquidity**
Debt/Equity, Current Ratio, Interest Coverage, DSCR (≈ EBITDA / Interest).

**Cash flow**
Free Cash Flow, Operating Cash Flow, Dividend Payout Ratio, CapEx / Revenue.

**Efficiency**
Cash Conversion Cycle (DIO + DSO − DPO), Inventory Turnover, DIO, DSO, DPO.

**Value creation**
Economic Value Added (≈ NOPAT − Invested Capital × WACC, default WACC 8 %, tax 25 %).

### Sector benchmarks

Each ticker is auto-classified into one of the seven buckets (`construction`, `financial`, `groceries`, `telecom`, `healthcare`, `energy`, `industrials`) via `etl/sectors.py`. The dashboard shows a 🟢/🔴 marker per KPI against the target ranges you provided (see `db/sector_benchmarks.sql`).

> Some sector-specific KPIs (NIM, NPL, CAR, ARPU, churn, same-store sales) are not exposed by yfinance and are stored as reference targets only.

## Data Quality

For every ETL run, `pa.dq_result` records checks such as:

- Ticker metadata / sector classification present
- Price history present, fresh (≤ 7 days), no duplicates, positive closes
- Latest annual revenue, net income, assets, equity present
- KPI plausibility (margins in a sensible range)

View them at:
- Dashboard → **Data Quality** page
- API: `GET /dq/latest`, `GET /dq/summary`

## Project layout

```
portfolio-analytics/
├── docker-compose.yml
├── .env / .env.example
├── db/
│   ├── init.sql                  # schema (pa.*)
│   └── sector_benchmarks.sql     # seed target ranges
├── etl/
│   ├── Dockerfile, requirements.txt
│   ├── main.py                   # scheduler + orchestrator
│   ├── config.py, extract.py, transform.py, dq.py, sectors.py, db.py
├── api/
│   ├── Dockerfile, requirements.txt
│   └── main.py                   # FastAPI
└── dashboard/
    ├── Dockerfile, requirements.txt
    └── app.py                    # Streamlit
```

## Common commands

```powershell
docker compose logs -f etl        # tail ETL logs
docker compose logs -f api        # tail API logs
docker compose exec db psql -U portfolio -d portfolio   # open psql
docker compose down               # stop
docker compose down -v            # stop + wipe the DB volume
```

## Notes & caveats

- Yahoo Finance is a best-effort free source. Some field labels change between ticker types; the ETL matches multiple label variants and stores `NULL` when a value is unavailable.
- WACC and tax rate used in ROIC/EVA are simple defaults (8 % / 25 %). Replace in `etl/transform.py` if you have per-ticker inputs.
- The scheduler runs in UTC inside the container. Adjust `REFRESH_CRON` accordingly.

## ETL tuning (yfinance rate limits)

Yahoo aggressively rate-limits `yfinance`. The ETL routes all requests through a `curl_cffi` session that impersonates a real browser TLS fingerprint (via `YF_IMPERSONATE`), which sidesteps the Cloudflare-level block that hits plain Python `requests`. On top of that it throttles between tickers and retries suspected 429s with exponential backoff + jitter. Tune via `.env`:

| Variable | Default | Purpose |
| --- | --- | --- |
| `YF_IMPERSONATE` | `chrome` | Browser TLS fingerprint used by `curl_cffi`. Set to another value (`chrome124`, `safari17_0`, ...) if the default gets blocked. Leave blank to disable and fall back to plain `requests` (usually 429s immediately). |
| `YF_REQUEST_DELAY_SEC` | `1.5` | Sleep between tickers within a single ETL run. |
| `YF_MAX_ATTEMPTS` | `5` | Max attempts per ticker before giving up (DQ then flags it). |
| `YF_BACKOFF_MIN_SEC` | `5` | Initial backoff after a suspected HTTP 429. |
| `YF_BACKOFF_MAX_SEC` | `60` | Upper bound on the backoff wait. |

Only responses that look transient (empty `info` **and** empty price history, or an explicit `429 / Too Many Requests` in the exception) trigger a retry. Genuinely delisted tickers fall through quickly and are recorded by the DQ layer.

## FAQ / Troubleshooting

### `RuntimeError: Database not reachable: ... could not translate host name "db"`

The `pa-etl` (or `pa-api`) container can't DNS-resolve the `db` service. Almost always this means the `pa-db` container is running but has been detached from the Compose network (e.g. after a Docker Desktop restart or a manual `docker network` command).

Verify:

```powershell
docker inspect pa-db --format '{{json .NetworkSettings.Networks}}'
```

If the object is empty or is missing `portfolio-analytics_default`, reset the stack:

```powershell
docker compose down
docker compose up -d
```

`down` (without `-v`) preserves the `pgdata` volume, so your data is safe.

If you can't take the stack down, you can reconnect the DB container in place — remember the alias, otherwise only `pa-db` will resolve, not `db`:

```powershell
docker network disconnect portfolio-analytics_default pa-db
docker network connect --alias db portfolio-analytics_default pa-db
```

### `yfinance: 429 Client Error: Too Many Requests` / `possibly delisted; no price data found`

Yahoo is rate-limiting the container. The ETL routes traffic through `curl_cffi` with a browser TLS fingerprint (see `YF_IMPERSONATE`), sleeps between tickers, and retries suspected 429s with exponential backoff. If you still see the error on *every* attempt (retries fire but each one is 429'd immediately) your IP has been temporarily banned by Yahoo. Try, in order:

1. Try a different TLS fingerprint — e.g. `YF_IMPERSONATE=chrome124` or `safari17_0`.
2. Increase `YF_REQUEST_DELAY_SEC` (try `3` or `5`).
3. Increase `YF_BACKOFF_MAX_SEC` (e.g. `120`).
4. Reduce the number of tickers in `TICKERS`, or split them across two `REFRESH_CRON` slots.
5. Wait 10–30 minutes — Yahoo bans are per-IP and time-limited. Do **not** keep the ETL retrying in the meantime; it will extend the ban. Stop it with `docker compose stop etl`.
6. Set `RUN_ON_STARTUP=false` while iterating so the container doesn't hammer Yahoo on every restart.

Apply changes with:

```powershell
docker compose up -d --force-recreate etl
```

The `possibly delisted; no price data found` message is often a *symptom* of the 429 (Yahoo returns an empty payload rather than a proper error), not an actual delisting. After the backoff clears, the same ticker usually works again.

### The dashboard is empty / shows no KPIs

The initial ETL run may still be in progress or may have been rate-limited. Check:

```powershell
docker compose logs -f etl
docker compose exec db psql -U portfolio -d portfolio -c "select ticker, count(*) from pa.price_daily group by 1 order by 1;"
```

If counts are zero, follow the yfinance FAQ above and then trigger a re-run:

```powershell
docker compose restart etl
```
