-- Future phase: affordability index
-- affordability_index = price_per_pack / daily_expenditure_per_capita

SELECT
    p.date,
    p.median_price_per_pack,
    NULL AS daily_expenditure_per_capita,
    NULL AS affordability_index,
    NULL AS packs_affordable_per_day
FROM mart_price_index p;
