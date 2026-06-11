# Indomie Market Pressure & Business Strategy Intelligence

A portfolio data project that analyzes whether Indomie still has pricing power when consumers are price-sensitive, competitors offer alternatives, macro cost pressure changes, and ICBP margin risk needs monitoring.

## What this project answers

- What is the current fair online price range for Indomie Goreng per pack?
- Is Tokopedia or Shopee cheaper in the current snapshot per 10 June 2026?
- How large is social price pain around Indomie and instant noodles?
- Is Indomie more expensive than competitors, and is the premium supported by demand signals?
- Do macro variables create cost-pressure context for instant noodles?
- Does ICBP financial data show margin risk that needs business attention?
- What pricing, promo, SKU, and channel recommendations follow from the data?

## Current data inventory

- Tokopedia Indomie raw listings: 1,468 rows.
- Tokopedia Indomie usable price index: 718 products after current quality filters.
- Shopee Indomie raw listings: 60 rows from logged-in browser session.
- Shopee Indomie usable price index: 36 products.
- Competitor Tokopedia listings: 576 raw rows across Mie Sedaap, Sarimi, Supermi, Gaga, and Lemonilo.
- Social records: 690 rows from YouTube, public social discovery, and logged-in browser snippets.
- Macro 5Y proxy: 5,018 daily rows and 244 monthly rows for USD/IDR, wheat, oil, and ICBP stock proxy.
- ICBP financial feed: 4 annual rows from Yahoo Finance/yfinance.

## Main current metrics

- Shopee median Indomie price per pack: Rp3,500.
- Tokopedia median Indomie price per pack: Rp3,700.
- Social price pain rate: 44.06% in the collected sample.
- Final Market Pressure Score: 26.4% (0-100 pressure index, lower = more stable), generated in `data/marts/mart_final_market_pressure_score.csv`.
- Dashboard asset: `dashboard/assets/market_pressure_intelligence.json`.

## Pipeline

Run the current pipeline pieces:

```bash
python scripts/extract_competitors.py --max-result 30
python scripts/transform_shopee.py
python scripts/extract_icbp_financials.py
python scripts/build_business_marts.py
```

Existing Indomie Tokopedia, Shopee, social, and macro files are used as inputs.

## Key output marts

- `data/marts/mart_marketplace_price_benchmark.csv`
- `data/marts/mart_competitor_positioning.csv`
- `data/marts/mart_social_topics.csv`
- `data/marts/mart_social_price_pain.csv`
- `data/marts/mart_macro_pressure_score.csv`
- `data/marts/mart_icbp_margin_risk.csv`
- `data/marts/mart_final_market_pressure_score.csv`

## Dashboard

Open:

```text
dashboard/index.html
```

The dashboard has 7 tabs:

1. Executive Summary
2. Marketplace Price Benchmark
3. Competitor Positioning
4. Consumer Pain and Social Voice
5. Macro Cost Pressure
6. ICBP Business Health
7. Strategic Recommendations

## Limitations

- Marketplace data is a public snapshot per 10 June 2026, not official Tokopedia or Shopee transaction data.
- Current marketplace price history has only one snapshot date, so it cannot be used as a 5-year Indomie price trend.
- Historical Indomie price data for 5 years was not found publicly and is not fabricated.
- BPS and macro variables are pressure proxies, not direct proof of Indomie price causality.
- Sold count is a demand proxy, not official sales.
- Social data is from snippets and visible public or logged-in pages, not a nationally representative sample.
- ICBP financial data from Yahoo Finance/yfinance should be validated with audited annual reports for final investor-grade analysis.

## Portfolio pitch

This project combines marketplace scraping, product-name cleaning, pack quantity parsing, social topic classification, competitor pricing, macro proxy scoring, ICBP financial metrics, and an executive dashboard to turn raw public data into pricing strategy recommendations for a real Indonesian FMCG product.
