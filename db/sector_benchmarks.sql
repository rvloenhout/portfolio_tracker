-- Sector benchmark ranges (from user's investment checklist)
-- Values expressed as fractions (e.g. 0.20 = 20%) where marked 'pct'.
INSERT INTO pa.sector_benchmark (sector_bucket, kpi, min_value, max_value, unit, direction, note) VALUES
-- ---------------------------------------------------------------------------
-- Construction
-- ---------------------------------------------------------------------------
('construction', 'revenue_growth_yoy',   0.02, 0.08, 'pct',   'range',         '2-8% YoY'),
('construction', 'gross_profit_margin',  0.20, 0.30, 'pct',   'range',         'Target 20-30%'),
('construction', 'operating_margin',     0.05, 0.10, 'pct',   'range',         '5-10%'),
('construction', 'net_profit_margin',    0.05, 0.10, 'pct',   'range',         'Target 5-10%'),
('construction', 'ebitda_margin',        0.08, 0.15, 'pct',   'range',         '8-15%'),
('construction', 'roe',                  0.10, 0.15, 'pct',   'range',         '10-15%'),
('construction', 'roa',                  0.05, 0.10, 'pct',   'range',         'Target 5-10%'),
('construction', 'roic',                 0.08, 0.12, 'pct',   'range',         '8-12%'),
('construction', 'current_ratio',        1.50, 2.00, 'ratio', 'range',         '1.5 - 2.0'),
('construction', 'debt_to_equity',       NULL, 1.00, 'ratio', 'lower_better',  'Below 1'),
('construction', 'interest_coverage',    3.00, NULL, 'x',     'higher_better', 'Above 3x'),
('construction', 'dividend_payout_ratio',0.20, 0.50, 'pct',   'range',         '20-50%'),
('construction', 'capex_to_revenue',     0.02, 0.05, 'pct',   'range',         '2-5%'),
('construction', 'pe_ratio',             8.00, 15.0, 'x',     'range',         '8-15x'),
('construction', 'pb_ratio',             0.80, 2.00, 'x',     'range',         '0.8-2x'),

-- ---------------------------------------------------------------------------
-- Financial (banking)
-- ---------------------------------------------------------------------------
('financial',    'revenue_growth_yoy',   0.03, 0.08, 'pct',   'range',         '3-8% YoY'),
('financial',    'operating_margin',     0.30, 0.45, 'pct',   'range',         '30-45%'),
('financial',    'net_profit_margin',    0.20, 0.30, 'pct',   'range',         '20-30%'),
('financial',    'roe',                  0.10, 0.15, 'pct',   'range',         '10-15%'),
('financial',    'roa',                  0.01, 0.015,'pct',   'range',         '1.0-1.5% (bank standard)'),
('financial',    'debt_to_equity',       NULL, 12.0, 'ratio', 'lower_better',  'Banks are highly leveraged; below 12'),
('financial',    'pe_ratio',             8.00, 14.0, 'x',     'range',         '8-14x'),
('financial',    'pb_ratio',             0.80, 1.50, 'x',     'range',         '0.8-1.5x'),
('financial',    'dividend_yield',       0.03, 0.06, 'pct',   'range',         '3-6%'),
('financial',    'dividend_payout_ratio',0.30, 0.50, 'pct',   'range',         '30-50%'),
('financial',    'net_interest_margin',  0.03, 0.04, 'pct',   'range',         '3-4% (not computed from yfinance)'),
('financial',    'cost_to_income',       NULL, 0.60, 'pct',   'lower_better',  'Below 60% (not computed)'),
('financial',    'npl_ratio',            NULL, 0.02, 'pct',   'lower_better',  'Below 2% (not computed)'),
('financial',    'capital_adequacy',     0.12, NULL, 'pct',   'higher_better', 'Above 12% (not computed)'),

-- ---------------------------------------------------------------------------
-- Groceries / Retail
-- ---------------------------------------------------------------------------
('groceries',    'revenue_growth_yoy',   0.02, 0.06, 'pct',   'range',         '2-6% YoY'),
('groceries',    'gross_profit_margin',  0.20, 0.25, 'pct',   'range',         '20-25%'),
('groceries',    'operating_margin',     0.03, 0.06, 'pct',   'range',         '3-6%'),
('groceries',    'net_profit_margin',    0.02, 0.05, 'pct',   'range',         '2-5%'),
('groceries',    'ebitda_margin',        0.06, 0.10, 'pct',   'range',         '6-10%'),
('groceries',    'roe',                  0.12, 0.20, 'pct',   'range',         '12-20%'),
('groceries',    'roa',                  0.05, 0.08, 'pct',   'range',         '5-8%'),
('groceries',    'roic',                 0.10, 0.15, 'pct',   'range',         '10-15%'),
('groceries',    'current_ratio',        0.80, 1.20, 'ratio', 'range',         '0.8-1.2 (retail turns fast)'),
('groceries',    'debt_to_equity',       NULL, 1.50, 'ratio', 'lower_better',  'Below 1.5'),
('groceries',    'interest_coverage',    5.00, NULL, 'x',     'higher_better', 'Above 5x'),
('groceries',    'inventory_turnover',   10.0, 15.0, 'x',     'range',         '10-15 times/year'),
('groceries',    'dio',                  20.0, 40.0, 'days',  'range',         '20-40 days'),
('groceries',    'cash_conversion_cycle',NULL, 15.0, 'days',  'lower_better',  'Below 15 days (negative preferred)'),
('groceries',    'dividend_yield',       0.02, 0.04, 'pct',   'range',         '2-4%'),
('groceries',    'dividend_payout_ratio',0.30, 0.50, 'pct',   'range',         '30-50%'),
('groceries',    'capex_to_revenue',     0.02, 0.04, 'pct',   'range',         '2-4%'),
('groceries',    'pe_ratio',             12.0, 20.0, 'x',     'range',         '12-20x'),
('groceries',    'same_store_sales_gr',  0.02, 0.04, 'pct',   'range',         '2-4% (not from yfinance)'),

-- ---------------------------------------------------------------------------
-- Telecom
-- ---------------------------------------------------------------------------
('telecom',      'revenue_growth_yoy',   0.00, 0.05, 'pct',   'range',         '0-5% YoY (mature)'),
('telecom',      'gross_profit_margin',  0.50, 0.65, 'pct',   'range',         '50-65%'),
('telecom',      'operating_margin',     0.15, 0.25, 'pct',   'range',         '15-25%'),
('telecom',      'net_profit_margin',    0.05, 0.12, 'pct',   'range',         '5-12%'),
('telecom',      'ebitda_margin',        0.30, 0.40, 'pct',   'range',         '30-40%'),
('telecom',      'roe',                  0.10, 0.20, 'pct',   'range',         '10-20%'),
('telecom',      'roa',                  0.03, 0.07, 'pct',   'range',         '3-7%'),
('telecom',      'roic',                 0.06, 0.10, 'pct',   'range',         '6-10%'),
('telecom',      'current_ratio',        0.70, 1.20, 'ratio', 'range',         '0.7-1.2'),
('telecom',      'debt_to_equity',       NULL, 1.50, 'ratio', 'lower_better',  'Below 1.5'),
('telecom',      'interest_coverage',    3.00, NULL, 'x',     'higher_better', 'Above 3x'),
('telecom',      'dividend_yield',       0.04, 0.07, 'pct',   'range',         '4-7% (income sector)'),
('telecom',      'dividend_payout_ratio',0.50, 0.80, 'pct',   'range',         '50-80%'),
('telecom',      'capex_to_revenue',     0.15, 0.20, 'pct',   'range',         '15-20%'),
('telecom',      'pe_ratio',             10.0, 18.0, 'x',     'range',         '10-18x'),
('telecom',      'pb_ratio',             1.00, 3.00, 'x',     'range',         '1-3x'),
('telecom',      'churn_rate',           NULL, 0.02, 'pct',   'lower_better',  'Below 2% (not from yfinance)'),

-- ---------------------------------------------------------------------------
-- Healthcare
-- ---------------------------------------------------------------------------
('healthcare',   'revenue_growth_yoy',   0.05, 0.10, 'pct',   'range',         '5-10% YoY'),
('healthcare',   'gross_profit_margin',  0.40, 0.60, 'pct',   'range',         '40-60%'),
('healthcare',   'operating_margin',     0.10, 0.15, 'pct',   'range',         '10-15%'),
('healthcare',   'net_profit_margin',    0.05, 0.10, 'pct',   'range',         '5-10%'),
('healthcare',   'ebitda_margin',        0.15, 0.25, 'pct',   'range',         '15-25%'),
('healthcare',   'roe',                  0.12, 0.20, 'pct',   'range',         '12-20%'),
('healthcare',   'roa',                  0.05, 0.10, 'pct',   'range',         '5-10%'),
('healthcare',   'roic',                 0.08, 0.15, 'pct',   'range',         '8-15%'),
('healthcare',   'current_ratio',        1.50, 2.00, 'ratio', 'range',         '1.5 - 2.0'),
('healthcare',   'debt_to_equity',       NULL, 1.00, 'ratio', 'lower_better',  'Below 1'),
('healthcare',   'interest_coverage',    5.00, NULL, 'x',     'higher_better', 'Above 5x'),
('healthcare',   'dividend_yield',       0.02, 0.04, 'pct',   'range',         '2-4%'),
('healthcare',   'dividend_payout_ratio',0.30, 0.60, 'pct',   'range',         '30-60%'),
('healthcare',   'capex_to_revenue',     0.05, 0.10, 'pct',   'range',         '5-10%'),
('healthcare',   'pe_ratio',             15.0, 25.0, 'x',     'range',         '15-25x'),
('healthcare',   'pb_ratio',             2.00, 4.00, 'x',     'range',         '2-4x'),

-- ---------------------------------------------------------------------------
-- Energy (integrated oil & gas / utilities)
-- ---------------------------------------------------------------------------
('energy',       'revenue_growth_yoy',   0.00, 0.10, 'pct',   'range',         '0-10% YoY (cyclical)'),
('energy',       'gross_profit_margin',  0.30, 0.40, 'pct',   'range',         '30-40%'),
('energy',       'operating_margin',     0.10, 0.20, 'pct',   'range',         '10-20%'),
('energy',       'net_profit_margin',    0.10, 0.15, 'pct',   'range',         '10-15%'),
('energy',       'ebitda_margin',        0.20, 0.30, 'pct',   'range',         '20-30%'),
('energy',       'roe',                  0.10, 0.15, 'pct',   'range',         '10-15%'),
('energy',       'roa',                  0.05, 0.10, 'pct',   'range',         '5-10%'),
('energy',       'roic',                 0.08, 0.12, 'pct',   'range',         '8-12%'),
('energy',       'current_ratio',        1.00, 1.50, 'ratio', 'range',         '1.0-1.5'),
('energy',       'debt_to_equity',       NULL, 1.00, 'ratio', 'lower_better',  'Below 1'),
('energy',       'interest_coverage',    5.00, NULL, 'x',     'higher_better', 'Above 5x'),
('energy',       'dividend_yield',       0.03, 0.06, 'pct',   'range',         '3-6%'),
('energy',       'dividend_payout_ratio',0.30, 0.60, 'pct',   'range',         '30-60%'),
('energy',       'capex_to_revenue',     0.20, 0.25, 'pct',   'range',         '20-25%'),
('energy',       'pe_ratio',             8.00, 15.0, 'x',     'range',         '8-15x'),
('energy',       'pb_ratio',             1.00, 2.50, 'x',     'range',         '1-2.5x'),

-- ---------------------------------------------------------------------------
-- Industrials / Electrical Equipment & Parts
-- Reference: diversified electrical & industrial names such as Siemens, ABB,
-- Schneider Electric, Rockwell Automation, Eaton, Emerson Electric.
-- ---------------------------------------------------------------------------
('industrials',  'revenue_growth_yoy',   0.03, 0.08, 'pct',   'range',         '3-8% YoY through-cycle'),
('industrials',  'gross_profit_margin',  0.28, 0.38, 'pct',   'range',         '28-38%'),
('industrials',  'operating_margin',     0.10, 0.15, 'pct',   'range',         '10-15%'),
('industrials',  'net_profit_margin',    0.06, 0.12, 'pct',   'range',         '6-12%'),
('industrials',  'ebitda_margin',        0.12, 0.20, 'pct',   'range',         '12-20%'),
('industrials',  'roe',                  0.12, 0.20, 'pct',   'range',         '12-20%'),
('industrials',  'roa',                  0.06, 0.10, 'pct',   'range',         '6-10%'),
('industrials',  'roic',                 0.10, 0.15, 'pct',   'range',         '10-15% (above WACC)'),
('industrials',  'current_ratio',        1.20, 2.00, 'ratio', 'range',         '1.2 - 2.0'),
('industrials',  'debt_to_equity',       NULL, 1.00, 'ratio', 'lower_better',  'Below 1'),
('industrials',  'interest_coverage',    5.00, NULL, 'x',     'higher_better', 'Above 5x'),
('industrials',  'inventory_turnover',   4.00, 8.00, 'x',     'range',         '4-8 turns/year'),
('industrials',  'dio',                  60.0, 120.0,'days',  'range',         '60-120 days'),
('industrials',  'cash_conversion_cycle',30.0, 80.0, 'days',  'range',         '30-80 days'),
('industrials',  'dividend_yield',       0.015,0.030,'pct',   'range',         '1.5-3.0%'),
('industrials',  'dividend_payout_ratio',0.30, 0.50, 'pct',   'range',         '30-50%'),
('industrials',  'capex_to_revenue',     0.03, 0.06, 'pct',   'range',         '3-6%'),
('industrials',  'pe_ratio',             15.0, 25.0, 'x',     'range',         '15-25x'),
('industrials',  'pb_ratio',             2.00, 5.00, 'x',     'range',         '2-5x')
ON CONFLICT (sector_bucket, kpi) DO UPDATE
    SET min_value = EXCLUDED.min_value,
        max_value = EXCLUDED.max_value,
        unit      = EXCLUDED.unit,
        direction = EXCLUDED.direction,
        note      = EXCLUDED.note;
