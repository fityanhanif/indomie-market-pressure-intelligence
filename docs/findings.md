# Findings

## Snapshot: 2026-06-10

This is not a final causal conclusion yet. It is the first expanded multi-source snapshot after adding Option A, Option C, and Option D while keeping the original Indomie/ICBP affordability blueprint.

## Current data coverage

- E-commerce: 1,468 deduplicated Tokopedia rows.
  - 793 target Indomie Goreng rows before price sanity filter.
  - 723 sanity-filtered target rows used for the price mart.
  - 266 unique sellers and 67 seller cities in the sanity-filtered target set.
- Social media: 690 records total.
  - YouTube: 297 rows, consisting of 90 video records and 207 comment records.
  - TikTok/X/Twitter/Instagram/Threads/Facebook public discovery: 194 rows.
  - Logged-in Chrome visible social snippets: 199 rows.
  - Additional platform split after combining discovery + logged-in snippets: X/Twitter 144, TikTok 114, Facebook 86, Instagram 47, Threads 2.
  - Lightweight combined price-pain signal remains exploratory, not final sentiment modeling.
- Brand website: 13 official Indomie product catalogue rows.
- BPS: 3 inflation indicators for Mei 2026.
- Bank Indonesia: 20 reference-rate rows covering JISDOR and BI-Rate.
- IDX/ICBP proxy: 38 rows of ICBP market/financial data via Yahoo Finance.
- Shopee: 0 usable product rows because the public API probe returned anti-bot/login responses.
- Price time-series: 1 real marketplace snapshot record created; marketplace trend will grow on repeated runs.
- Historical macro/input-cost time-series: 5 years backward from current run date.
  - 5,018 daily rows from 2021-06-10 to 2026-06-10.
  - 244 monthly rows across ICBP.JK, USD/IDR, wheat futures, and crude oil futures.

## Early signals

1. Tokopedia marketplace median price per pack for target Indomie Goreng listings is Rp3,708.33 in the expanded 2026-06-10 snapshot.
2. The sanity-filtered observed price-per-pack range is Rp1,705.00 to Rp9,916.72.
3. The larger Tokopedia sample is materially stronger than the MVP sample: 723 usable target rows versus the previous 135 target rows.
4. YouTube records show a visible price-pain discussion sample: 98 rows are flagged by the lightweight keyword triage as `price_pain`. Logged-in Chrome social scraping added 199 visible snippets across X/Twitter, TikTok, Instagram, and Facebook, with 138 flagged as `price_pain`. This is evidence of discussion volume, not a final sentiment conclusion.
5. BPS reported Mei 2026 general inflation at 3.08% y-on-y, 0.28% m-to-m, and 1.35% y-to-d.
6. Bank Indonesia table extraction captured JISDOR at Rp18.141/USD and BI-Rate at 5.50% for 9 Juni 2026.
7. ICBP public proxy data captured Rp6.325/share latest close and income-statement rows, but audited IDX/ICBP filings should still be used for final margin analysis.
8. The 5-year historical layer now gives backward-looking context from 2021-06 to 2026-06 for ICBP market price, rupiah pressure, wheat input-cost proxy, and crude/logistics proxy.
9. Consumer Pain Index is now implemented, not just planned: CPI = 43.2 / 100, risk level `Medium`.
10. CPI drivers in the current snapshot: marketplace price score 35.4, social price-pain score 44.1, and macro/input-cost pressure score 51.3.
11. The 3-month macro-led risk outlook remains `Medium`: 41.3 in 2026-07, 42.1 in 2026-08, and 42.9 in 2026-09.

## Not final yet

The project now has enough rows for a more credible portfolio baseline. It also has a valid 5-year backward time-series for macro/input-cost/company proxies. However, one-day marketplace price data still cannot prove a product-price trend by itself. Historical Tokopedia/Shopee product prices are not backfilled because that would be fabricated; real marketplace trends require repeated future snapshots or a verified external historical price archive.
