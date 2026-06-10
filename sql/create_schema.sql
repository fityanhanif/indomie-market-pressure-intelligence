-- Indomie Affordability Index warehouse schema

CREATE TABLE IF NOT EXISTS dim_product (
    product_id INTEGER PRIMARY KEY,
    product_name TEXT,
    brand TEXT,
    variant TEXT,
    pack_quantity INTEGER,
    category TEXT
);

CREATE TABLE IF NOT EXISTS dim_seller (
    seller_id INTEGER PRIMARY KEY,
    seller_name TEXT,
    seller_city TEXT,
    platform TEXT
);

CREATE TABLE IF NOT EXISTS fact_ecommerce_snapshot (
    snapshot_id INTEGER PRIMARY KEY,
    scrape_date DATE,
    platform TEXT,
    product_name TEXT,
    seller_name TEXT,
    seller_city TEXT,
    price DOUBLE,
    original_price DOUBLE,
    discount_rate DOUBLE,
    pack_quantity INTEGER,
    price_per_pack DOUBLE,
    sold_count DOUBLE,
    rating DOUBLE,
    review_count DOUBLE,
    estimated_gmv DOUBLE,
    product_url TEXT
);

CREATE TABLE IF NOT EXISTS fact_macro_indicators (
    date DATE PRIMARY KEY,
    usd_idr DOUBLE,
    bi_rate DOUBLE,
    inflation_rate DOUBLE,
    food_inflation DOUBLE,
    transport_inflation DOUBLE,
    cpi DOUBLE
);

CREATE TABLE IF NOT EXISTS fact_icbp_financials (
    period TEXT PRIMARY KEY,
    revenue DOUBLE,
    gross_profit DOUBLE,
    cogs DOUBLE,
    net_profit DOUBLE,
    gross_margin DOUBLE,
    net_margin DOUBLE,
    cogs_ratio DOUBLE
);
