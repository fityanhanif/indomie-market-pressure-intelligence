-- Daily Indomie price index from cleaned e-commerce snapshots

WITH daily_price AS (
    SELECT
        scrape_date AS date,
        median(price_per_pack) AS median_price_per_pack,
        min(price_per_pack) AS min_price_per_pack,
        max(price_per_pack) AS max_price_per_pack,
        count(*) AS product_count,
        median(sold_count) AS median_sold_count
    FROM fact_ecommerce_snapshot
    WHERE lower(product_name) LIKE '%indomie%'
      AND lower(product_name) LIKE '%goreng%'
    GROUP BY scrape_date
), baseline AS (
    SELECT median_price_per_pack AS baseline_price
    FROM daily_price
    ORDER BY date
    LIMIT 1
)
SELECT
    d.*,
    d.median_price_per_pack / b.baseline_price * 100 AS price_index
FROM daily_price d
CROSS JOIN baseline b
ORDER BY d.date;
