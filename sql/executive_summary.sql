-- Executive summary placeholder for final dashboard

SELECT
    max(date) AS latest_date,
    max(price_index) AS latest_price_index,
    avg(median_price_per_pack) AS avg_price_per_pack,
    sum(product_count) AS listing_observations
FROM mart_price_index;
