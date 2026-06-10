# Limitations

1. Marketplace data is public listing data, not official transaction data from Tokopedia, Shopee, Indofood, or ICBP.
2. Sold count is a demand proxy, not actual daily sales volume.
3. Estimated GMV is a rough proxy and must not be interpreted as official revenue.
4. Product title parsing can misclassify pack quantity, especially for bundles and mixed packages.
5. Seller pricing can include shipping strategy, reseller markup, regional variation, and temporary promotion effects.
6. Social media scraping only covers public/visible content that is accessible at collection time. YouTube has video/comment rows; TikTok, X/Twitter, Instagram, Threads, and Facebook combine public search-result discovery with logged-in Chrome visible search snippets. These rows are not full timelines, private comments, or official API exports.
7. Indonesian sentiment analysis can be biased by slang, sarcasm, abbreviations, and short comments.
8. Marketplace product-price forecasting requires repeated real snapshots, ideally at least 14-30 days.
9. Historical Tokopedia/Shopee product prices are not backfilled. The 5-year backward time-series uses real macro/input-cost/company proxies, not fabricated product listing prices.
10. ICBP financial data represents the company or business segment, not only Indomie Goreng Original.
11. Wheat futures, crude oil futures, and USD/IDR are pressure proxies; they are not direct procurement costs paid by ICBP.
12. Correlation between macro indicators and marketplace prices does not prove causality.
