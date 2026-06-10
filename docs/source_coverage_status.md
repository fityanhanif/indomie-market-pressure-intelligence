# Source Coverage Status

This file tracks which sources have been collected versus which sources are planned.

## Current Collected Data — 2026-06-10

### E-commerce

- Tokopedia listings: collected and expanded under Option A
  - Raw rows after cross-query deduplication: 1,468
  - Query manifest rows: 26, all `ok`
  - Cleaned staging rows: 1,468
  - Target Indomie Goreng rows before price sanity filter: 793
  - Target rows after price-per-pack sanity filter: 723
  - Unique sellers in sanity-filtered target set: 266
  - Unique seller cities in sanity-filtered target set: 67
  - Dashboard mart rows: 1 snapshot date
  - Latest median price per pack: Rp3,708.33
  - Latest sanity-filtered min-max price per pack: Rp1,705.00 - Rp9,916.72
  - Query manifest: `data/raw/status/tokopedia_query_manifest_20260610.csv`
- Shopee: probed but blocked
  - Product rows used: 0
  - Evidence file: `data/raw/shopee/shopee_probe_20260610.csv`
  - Reason: public API returned anti-bot/login response, so the project records the blocker instead of fabricating Shopee prices.

### Social media / public comments

- YouTube: collected and expanded under Option C
  - Rows: 297
  - Composition: 90 video search records + 207 comment records
  - File: `data/raw/social/youtube_mentions_20260610.csv`
  - Query scope: 8 price-pressure/affordability queries around Indomie and mie instan
  - Lightweight label counts:
    - `neutral_or_unclear`: 186
    - `price_pain`: 98
    - `positive_or_value`: 13
  - Note: this label is a keyword triage label, not a final sentiment model.
- Additional social platforms: collected as public search discovery plus logged-in Chrome visible search snippets, not full private timeline/comment scraping
  - Public discovery file: `data/raw/social/social_platform_discovery_20260610.csv`
  - Logged-in browser file: `data/raw/social/social_loggedin_browser_20260610.csv`
  - Probe evidence: `data/raw/status/social_platform_probe_20260610.csv`
  - Search status: `data/raw/status/social_platform_search_status_20260610.csv`
  - Logged-in browser status: `data/raw/status/social_loggedin_browser_status_20260610.csv`
  - Rows: 393
  - By platform:
    - X/Twitter: 144
    - TikTok: 114
    - Facebook: 86
    - Instagram: 47
    - Threads: 2
  - Lightweight label counts:
    - `price_pain`: 206
    - `neutral_or_unclear`: 162
    - `positive_or_value`: 25
  - Logged-in Chrome layer notes: 199 visible snippets were captured from platform search pages through the user's existing Chrome login. Threads produced 0 logged-in rows in this run; Instagram produced sparse rows; X/Twitter, TikTok, and Facebook produced usable visible snippets.
  - Direct probe notes: Instagram redirected to login in no-session HTTP; Facebook search returned 404 in no-session HTTP; Threads mostly returned login/limited snippets; X/Twitter and TikTok returned JS-heavy shells. Public search snippets and logged-in visible snippets are retained as bounded evidence rows, not treated as complete platform populations.

### Price time-series / trend layer

- Real marketplace snapshot history created under Option D
  - CSV: `data/marts/mart_price_snapshot_history.csv`
  - Parquet: `data/marts/mart_price_snapshot_history.parquet`
  - Dashboard asset: `dashboard/assets/price_timeseries.json`
  - Current records: 1 date/platform snapshot
  - Important: marketplace product prices are not backfilled because current public marketplace extraction does not expose historical listing prices.
- Historical macro/input-cost/company proxy time-series added for 5 years backward from the current run date
  - Daily raw file: `data/raw/historical/historical_market_proxies_daily_20260610.csv`
  - Monthly mart: `data/marts/mart_historical_macro_timeseries_5y.csv`
  - Dashboard asset: `dashboard/assets/historical_macro_timeseries.json`
  - Date range: 2021-06-10 to 2026-06-10
  - Daily rows: 5,018
  - Monthly rows: 244
  - Series:
    - `ICBP.JK`: ICBP share price, 1,203 daily rows
    - `IDR=X`: USD/IDR exchange rate, 1,300 daily rows
    - `ZW=F`: wheat futures, 1,257 daily rows
    - `CL=F`: WTI crude oil futures, 1,258 daily rows
  - Reason for 5 years: long enough to cover post-pandemic inflation, commodity shocks, rupiah pressure, and recent 2026 context, while still compact enough for a portfolio dashboard.

### Brand website

- Indomie official website: collected
  - Rows: 13 official product catalogue rows
  - File: `data/raw/brand/indomie_official_products_20260610.csv`
  - Note: direct HTTP request is rejected by the site, so product names/descriptions were captured through browser extraction from `https://www.indomie.com/products`.

### BPS

- BPS inflation release: collected
  - Rows: 3 indicators
  - File: `data/raw/bps/bps_inflation_release_20260610.csv`
  - Indicators: Mei 2026 inflation y-on-y 3.08%, m-to-m 0.28%, y-to-d 1.35%
  - Note: BPS PDF download endpoint returned a server-side fatal-error HTML page during this run, so the CSV records the public release page/snippet values and the blocker note.

### Bank Indonesia

- BI reference rates: collected
  - Rows: 20
  - File: `data/raw/bi/bi_reference_rates_20260610.csv`
  - Latest JISDOR captured: Rp18.141/USD on 9 Juni 2026
  - Latest BI-Rate captured: 5.50% on 9 Juni 2026
  - Note: direct requests to BI were reset by the remote host, so the tables were captured through browser table extraction.

### IDX / ICBP

- ICBP proxy market and financial data: collected
  - Rows: 38
  - File: `data/raw/idx/icbp_yfinance_20260610.csv`
  - Latest close captured: Rp6.325/share on 2026-06-10
  - Source used: Yahoo Finance ticker `ICBP.JK`
  - Limitation: this is a public proxy source. Final audited financial reporting should still be replaced/validated against IDX or ICBP filings.

## Source manifest

Generated manifest: `data/raw/status/source_status_20260610.csv`

- Shopee: blocked, 0 rows
- YouTube: ok, 297 rows
- Additional social public discovery: ok, 194 rows
  - X/Twitter: 54
  - Facebook: 49
  - TikTok: 46
  - Instagram: 43
  - Threads: 2
- Additional social logged-in Chrome snippets: ok, 199 rows
  - X/Twitter: 90
  - TikTok: 68
  - Facebook: 37
  - Instagram: 4
  - Threads: 0
- Combined additional social platforms: ok, 393 rows
  - X/Twitter: 144
  - TikTok: 114
  - Facebook: 86
  - Instagram: 47
  - Threads: 2
- Indomie official website: ok, 13 rows
- BPS: ok, 3 rows
- Bank Indonesia: ok, 20 rows
- IDX/ICBP proxy: ok, 38 rows

Total current non-status rows collected in this run: 2,232 rows, excluding 5,018 daily historical proxy rows.

## Correct Project Interpretation

The project is still blueprint-aligned: the core question remains Indomie/ICBP affordability pressure. Option A expanded Tokopedia coverage, Option C expanded public social signals, and Option D added a real repeated-snapshot time-series layer. Shopee remains explicitly blocked, not ignored.
