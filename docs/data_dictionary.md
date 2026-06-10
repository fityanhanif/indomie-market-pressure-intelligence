# Data Dictionary

## raw_ecommerce_products

Raw marketplace product listings.

- `scrape_date`: Date/time when the listing was scraped.
- `platform`: Marketplace source, e.g. Tokopedia.
- `product_name`: Original product title from marketplace.
- `seller_name`: Seller/shop display name.
- `seller_city`: Seller location if available.
- `price_text`: Original price text if available.
- `price`: Listed price in IDR numeric format.
- `original_price`: Original listed price before discount, if available.
- `discount_rate`: Discount percentage as decimal or percentage.
- `sold_count`: Public sold count proxy.
- `rating`: Product rating.
- `review_count`: Number of reviews.
- `product_url`: Product listing URL.

## stg_ecommerce_products

Cleaned marketplace product records.

- `scrape_date`: Snapshot date.
- `platform`: Marketplace source.
- `product_name`: Original product title.
- `clean_product_name`: Normalized lowercase product title.
- `brand`: Parsed brand, e.g. Indomie or Mie Sedaap.
- `variant`: Parsed variant, e.g. Goreng Original.
- `pack_quantity`: Estimated number of packs in the listing.
- `seller_name`: Seller/shop display name.
- `seller_city`: Seller city.
- `price`: Listed price in IDR.
- `original_price`: Original price before discount.
- `discount_rate`: Discount rate.
- `price_per_pack`: `price / pack_quantity`.
- `sold_count`: Demand proxy.
- `rating`: Product rating.
- `review_count`: Review count.
- `product_url`: Product URL.
- `is_target_product`: Boolean flag for Indomie Goreng Original relevant listings.

## mart_price_index

Dashboard-ready price tracking mart.

- `date`: Snapshot date.
- `median_price_per_pack`: Median cleaned price per pack.
- `min_price_per_pack`: Minimum cleaned price per pack.
- `max_price_per_pack`: Maximum cleaned price per pack.
- `product_count`: Number of valid listings.
- `median_sold_count`: Median sold count proxy.
- `price_index`: `median_price_current / median_price_baseline * 100`.

## Future Tables

### fact_social_sentiment

- `post_date`
- `platform`
- `keyword`
- `text_clean`
- `sentiment_label`
- `sentiment_score`
- `topic_label`
- `likes`
- `comments`
- `shares`
- `views`

### fact_macro_indicators

- `date`
- `usd_idr`
- `bi_rate`
- `inflation_rate`
- `food_inflation`
- `transport_inflation`
- `cpi`

### fact_icbp_financials

- `period`
- `revenue`
- `gross_profit`
- `cogs`
- `net_profit`
- `gross_margin`
- `net_margin`
- `cogs_ratio`
