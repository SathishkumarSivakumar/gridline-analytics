-- Project 1: Retail Sales Analytics SQL Queries (SQLite / ANSI SQL compatible)

-- 1. Executive KPI Summary (Completed Orders)
SELECT
    COUNT(DISTINCT order_id) AS completed_orders,
    SUM(quantity) AS total_units_sold,
    ROUND(SUM(gross_sales_usd), 2) AS gross_sales_usd,
    ROUND(SUM(net_sales_usd), 2) AS net_sales_usd,
    ROUND(SUM(profit_usd), 2) AS total_profit_usd,
    ROUND(SUM(profit_usd) * 100.0 / NULLIF(SUM(net_sales_usd), 0), 2) AS profit_margin_pct,
    ROUND(SUM(net_sales_usd) / COUNT(DISTINCT order_id), 2) AS avg_order_value_usd
FROM fact_sales
WHERE is_returned = 0;

-- 2. Regional & Store Format Performance
SELECT
    s.region,
    s.country,
    s.store_name,
    s.store_format,
    COUNT(f.order_id) AS orders,
    ROUND(SUM(f.net_sales_usd), 2) AS net_sales_usd,
    ROUND(SUM(f.profit_usd), 2) AS profit_usd,
    ROUND(SUM(f.profit_usd) * 100.0 / NULLIF(SUM(f.net_sales_usd), 0), 2) AS margin_pct
FROM fact_sales f
JOIN dim_stores s ON f.store_id = s.store_id
WHERE f.is_returned = 0
GROUP BY s.region, s.country, s.store_name, s.store_format
ORDER BY net_sales_usd DESC;

-- 3. Category & Product Margin Breakdown
SELECT
    p.category,
    p.product_name,
    SUM(f.quantity) AS units_sold,
    ROUND(SUM(f.net_sales_usd), 2) AS net_sales_usd,
    ROUND(SUM(f.profit_usd), 2) AS profit_usd,
    ROUND(AVG(f.discount_pct) * 100, 2) AS avg_discount_pct,
    ROUND(SUM(f.profit_usd) * 100.0 / NULLIF(SUM(f.net_sales_usd), 0), 2) AS margin_pct
FROM fact_sales f
JOIN dim_products p ON f.product_id = p.product_id
WHERE f.is_returned = 0
GROUP BY p.category, p.product_name
ORDER BY profit_usd DESC;

-- 4. Monthly Sales Trend with Month-over-Month Growth (Window Function)
WITH monthly AS (
    SELECT
        SUBSTR(order_date, 1, 7) AS year_month,
        ROUND(SUM(net_sales_usd), 2) AS net_sales_usd,
        ROUND(SUM(profit_usd), 2) AS profit_usd
    FROM fact_sales
    WHERE is_returned = 0
    GROUP BY SUBSTR(order_date, 1, 7)
)
SELECT
    year_month,
    net_sales_usd,
    profit_usd,
    LAG(net_sales_usd) OVER (ORDER BY year_month) AS prev_month_sales,
    ROUND((net_sales_usd - LAG(net_sales_usd) OVER (ORDER BY year_month)) * 100.0
          / NULLIF(LAG(net_sales_usd) OVER (ORDER BY year_month), 0), 2) AS mom_growth_pct
FROM monthly
ORDER BY year_month;

-- 5. Discount Impact on Profitability & Return Rate
SELECT
    ROUND(discount_pct * 100, 0) AS discount_tier_pct,
    COUNT(*) AS total_orders,
    SUM(is_returned) AS returned_orders,
    ROUND(SUM(is_returned) * 100.0 / COUNT(*), 2) AS return_rate_pct,
    ROUND(SUM(CASE WHEN is_returned = 0 THEN profit_usd ELSE 0 END) * 100.0
          / NULLIF(SUM(CASE WHEN is_returned = 0 THEN net_sales_usd ELSE 0 END), 0), 2) AS net_margin_pct
FROM fact_sales
GROUP BY ROUND(discount_pct * 100, 0)
ORDER BY discount_tier_pct;
