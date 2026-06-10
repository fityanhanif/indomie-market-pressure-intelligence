# Methodology

## Phase 1: E-Commerce Price Tracker

### 1. Extract

Collect public marketplace listings using keywords related to Indomie Goreng Original.

Target keywords:

```text
indomie goreng
indomie goreng original
indomie goreng isi 40
indomie goreng karton
indomie goreng 1 dus
```

Raw data is saved to:

```text
data/raw/ecommerce_tokopedia_YYYYMMDD.csv
```

### 2. Product Cleaning

Product titles are normalized by:

1. Lowercasing text.
2. Removing excessive whitespace.
3. Standardizing common title patterns.
4. Detecting brand.
5. Detecting variant.
6. Extracting pack quantity.

### 3. Inclusion Rules

Include products that match:

```text
indomie goreng
indomie goreng original
indomie goreng isi 40
indomie goreng karton
indomie goreng dus
```

### 4. Exclusion Rules

Exclude products that are not target products:

```text
rendang
ayam bawang
soto
aceh
jumbo
bundle campur
random snack package
```

Competitor products such as Mie Sedaap should be stored separately for benchmark analysis, not mixed into the main Indomie price index.

### 5. Pack Quantity Logic

Examples:

```text
isi 40 -> 40
1 dus -> 40
1 karton -> 40
isi 5 -> 5
paket 10 -> 10
no quantity detected -> 1
```

Then:

```text
price_per_pack = price / pack_quantity
```

### 6. Price Index

Initial MVP baseline:

```text
price_index = median_price_today / median_price_first_snapshot * 100
```

After more data is available, use first month median as a more stable baseline.

### 7. Sanity Filter

Before mart aggregation, MVP applies a conservative price-per-pack sanity filter:

```text
1500 <= price_per_pack <= 10000
```

This removes obvious parser/bundle outliers. The threshold must be reviewed after manual QA and should be documented in findings.

### 8. Mart Build

The price mart aggregates daily data into:

```text
median_price_per_pack
min_price_per_pack
max_price_per_pack
product_count
median_sold_count
price_index
```

### 8. Dashboard Export

Dashboard-ready JSON is exported to:

```text
dashboard/assets/price_summary.json
```

## Consumer Pain Index

The dashboard now builds a transparent Consumer Pain Index (CPI) from three components:

```text
CPI = 35% marketplace price score
    + 35% social price-pain score
    + 30% macro/input-cost pressure score
```

Current implementation:

1. **Marketplace price score**
   - Uses the latest real Tokopedia snapshot median price per pack.
   - Rp3,000/pack is treated as the low-pressure floor.
   - Rp5,000/pack is treated as the psychological affordability threshold.
   - This is a threshold score, not a claimed historical price trend.

2. **Social price-pain score**
   - Combines YouTube, public social discovery, and visible logged-in browser snippets.
   - Score is the share of rows labelled `price_pain` by lightweight keyword triage.
   - This is directional social listening, not a complete sentiment census.

3. **Macro pressure score**
   - Uses the latest 5-year indexed proxy values for USD/IDR, wheat futures, and crude oil futures.
   - Average index is scaled from 90-130 into a 0-100 pressure score.
   - These proxies provide pressure context, not causal proof.

Outputs:

```text
data/marts/mart_consumer_pain_index.csv
data/marts/mart_consumer_pain_index.parquet
dashboard/assets/consumer_pain_index.json
```

## Forecast & Risk Outlook

Forecasting is intentionally bounded:

- **Allowed now:** 3-month macro-led Consumer Pain Index risk outlook.
- **Not allowed yet:** direct historical/forward Indomie marketplace price forecast from only one real marketplace snapshot.

The current forecast uses a simple linear baseline over the latest 18 monthly macro pressure observations. Marketplace and social inputs are held constant until repeated real snapshots exist. Direct product-price forecasting should be activated only after at least 8-12 repeated marketplace snapshots, preferably 14-30 days of data.

## Later Phase Methods

### Consumer Sentiment

- Clean Indonesian text.
- Classify sentiment: positive, neutral, negative.
- Classify topic: price, promo, portion, taste, nostalgia, brand switching.
- Replace lightweight keyword triage with stronger Indonesian NLP / aspect-based sentiment once labelled data exists.

### Macro Pressure

- Join marketplace price index with BPS and BI indicators.
- Calculate inflation gap.
- Run correlation and lag correlation with USD/IDR only after enough repeated marketplace snapshots exist.

### ICBP Financial Context

- Extract revenue, gross profit, COGS, net profit.
- Calculate gross margin, net margin, COGS ratio.
- Compare marketplace price pressure with margin trend.
