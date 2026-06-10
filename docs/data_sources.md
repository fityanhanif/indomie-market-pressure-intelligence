# Data Sources

## 1. E-Commerce Marketplace

**Collected source:** Tokopedia public product listings  
**Probed source:** Shopee public API/listings  
**Purpose:** Monitor listed price, discount, seller location, rating, review count, and sold-count proxy.

### Current status

- Tokopedia: collected through `tokopaedi`; latest expanded run produced 1,468 deduplicated raw rows.
- Shopee: probed but blocked by anti-bot/login response; no Shopee product prices are used yet.

### Expanded Tokopedia Search Keywords

The expanded Option A extractor keeps the scope on Indomie/ICBP affordability, not a broad competitor benchmark. Current keyword families:

```text
indomie goreng
indomie goreng original
indomie mie goreng
indomie goreng spesial
indomie goreng jumbo
indomie goreng pedas / hot spicy
indomie goreng rendang / aceh / cabe ijo / sambal matah / iga penyet / cakalang
indomie goreng 1 dus / isi 40 / karton / dus
indomie goreng 5 pcs / 10 pcs / 1 pcs
indomie per bungkus
indomie official goreng
indomie goreng murah
mie instan indomie goreng
```

The query manifest is saved to `data/raw/status/tokopedia_query_manifest_20260610.csv` so the portfolio can show which terms were attempted.

### Fields Collected

```text
scrape_date
platform
source_query
product_name
brand
variant
pack_quantity
seller_name
seller_city
price
original_price
discount_rate
price_per_pack
sold_count
rating
review_count
product_url
```

### Notes

- Sold count is a demand proxy, not official sales data.
- Estimated GMV is a rough proxy, not official revenue.
- Repeated snapshots are required for trend analysis.
- Shopee is not ignored; it is recorded as blocked until a stable compliant extraction path exists.
- Cross-query deduplication is applied by product URL or conservative fallback key.

## 2. Social Media / Public Comments

**Collected source A:** YouTube search results and sample comments via `yt-dlp`.  
**Collected source B:** TikTok, X/Twitter, Instagram, Threads, and Facebook public search-result discovery via `ddgs`.  
**Collected source C:** logged-in Chrome visible search-page snippets for TikTok, X/Twitter, Instagram, Threads, and Facebook via BYOB browser automation.  
**Purpose:** Detect consumer perception about price, portion, promo, taste, and brand switching, while keeping every row aligned to the Indomie affordability blueprint.

### YouTube Option C Keywords

```text
indomie harga naik mahal mie instan
harga indomie naik
indomie mahal
mie instan mahal indonesia
indomie shrinkflation kecil
harga mie instan naik
indomie goreng mahal
inflasi makanan indomie
```

### Fields

```text
scrape_date
platform
record_type
source_query
video_id
title
channel
view_count
url
text
sentiment_label
```

`sentiment_label` is a lightweight keyword triage field with values such as `price_pain`, `positive_or_value`, and `neutral_or_unclear`. It is useful for dashboard exploration, but it is not a final NLP model.

### Additional social platform discovery

Collected platforms:

```text
TikTok
X/Twitter
Instagram
Threads
Facebook
```

Current output files:

```text
data/raw/social/social_platform_discovery_20260610.csv
data/raw/social/social_loggedin_browser_20260610.csv
data/raw/status/social_platform_probe_20260610.csv
data/raw/status/social_platform_search_status_20260610.csv
data/raw/status/social_loggedin_browser_status_20260610.csv
```

Current additional social rows, excluding YouTube:

```text
Total: 393
X/Twitter: 144
TikTok: 114
Facebook: 86
Instagram: 47
Threads: 2
```

Breakdown:

```text
Public search-result discovery: 194 rows
Logged-in Chrome visible snippets: 199 rows
```

Methodology note: `social_platform_discovery` rows are public search-result snippets and URLs collected through `ddgs`. `social_loggedin_browser` rows are visible text snippets from the user's logged-in Chrome session, collected from platform search pages only. They are not official API exports, private data, or full comment/timeline dumps. Direct platform probes and logged-in scrape status files are saved separately because several platforms still expose JS-heavy, search-limited, or sparse results. This keeps the project honest and avoids fabricated comments.

## 3. Price Time-Series

**Collected layer A:** real marketplace repeated-snapshot history.  
**Collected layer B:** 5-year historical macro/input-cost/company proxy series.  
**Purpose:** Track current marketplace price going forward, while giving the dashboard a valid backward-looking pressure context.

Current marketplace snapshot files:

```text
data/marts/mart_price_snapshot_history.csv
data/marts/mart_price_snapshot_history.parquet
dashboard/assets/price_timeseries.json
```

Current 5-year historical files:

```text
data/raw/historical/historical_market_proxies_daily_20260610.csv
data/marts/mart_historical_macro_timeseries_5y.csv
data/marts/mart_historical_macro_timeseries_5y.parquet
dashboard/assets/historical_macro_timeseries.json
```

### 5-year series

```text
ICBP.JK = ICBP share price, company-market context
IDR=X   = USD/IDR exchange rate, currency pressure
ZW=F    = wheat futures, flour/input-cost proxy
CL=F    = WTI crude oil futures, energy/logistics proxy
```

Date range: 2021-06-10 to 2026-06-10.

Why 5 years: this covers post-pandemic inflation, global commodity volatility, rupiah pressure, and the current 2026 period. It is long enough to show cycles, but not so long that the portfolio dashboard becomes a macroeconomics project.

Important limitation: historical marketplace product prices are not backfilled. Tokopedia/Shopee historical listing prices are not available from the current public extraction path, so filling 5 years of product price would be fabricated. The valid compromise is: marketplace prices grow forward from real snapshots; macro/input-cost/company proxies go backward for 5 years.

## 4. Brand and Company Websites

**Collected source:** Indomie official product page.  
**Purpose:** Validate product catalog, official variants, pack formats, and campaign language.

Current file: `data/raw/brand/indomie_official_products_20260610.csv`

Direct HTTP requests to `indomie.com/products` returned `Request Rejected`, so product names and descriptions were captured through browser extraction.

## 5. BPS

**Collected source:** BPS public inflation release for Mei 2026.  
**Purpose:** Inflation and consumer purchasing power context.

Current indicators:

```text
Inflasi y-on-y Mei 2026: 3.08%
Inflasi m-to-m Mei 2026: 0.28%
Inflasi y-to-d Mei 2026: 1.35%
```

Still planned:

```text
inflasi_makanan_minuman
inflasi_transportasi
indeks_harga_konsumen
pengeluaran_per_kapita
```

## 6. Bank Indonesia

**Collected source:** BI public JISDOR and BI-Rate tables through browser table extraction.  
**Purpose:** Macro pressure context.

Current indicators:

```text
JISDOR USD/IDR
BI-Rate
```

Latest captured values:

```text
JISDOR: Rp18.141/USD on 9 Juni 2026
BI-Rate: 5.50% on 9 Juni 2026
```

## 7. IDX / ICBP Financial Reports

**Collected proxy source:** Yahoo Finance `ICBP.JK`.  
**Purpose:** Company-level context for market price, revenue, margin, COGS, and pricing power.

Current fields:

```text
price close
volume
Total Revenue
Cost Of Revenue
Gross Profit
Normalized EBITDA
Net Income
```

Limitation: Yahoo Finance is a convenient public proxy. Final audited analysis should validate or replace these rows with IDX/ICBP annual reports and financial statements.
