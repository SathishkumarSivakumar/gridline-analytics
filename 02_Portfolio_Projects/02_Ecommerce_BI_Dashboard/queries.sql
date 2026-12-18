-- Project 2: E-Commerce Business Intelligence SQL Queries

-- 1. Executive Unit Economics Summary
SELECT
    COUNT(CASE WHEN order_status = 'Delivered' THEN 1 END) AS delivered_orders,
    COUNT(CASE WHEN order_status = 'Returned' THEN 1 END) AS returned_orders,
    COUNT(CASE WHEN order_status = 'Cancelled' THEN 1 END) AS cancelled_orders,
    ROUND(SUM(CASE WHEN order_status = 'Delivered' THEN net_revenue_usd ELSE 0 END), 2) AS delivered_net_revenue_usd,
    ROUND(SUM(CASE WHEN order_status = 'Delivered' THEN contribution_margin_usd ELSE 0 END), 2) AS total_contribution_margin_usd,
    ROUND(AVG(CASE WHEN order_status = 'Delivered' THEN net_revenue_usd END), 2) AS avg_order_value_usd
FROM fact_orders;

-- 2. Channel ROAS, CAC & Revenue Attribution
WITH channel_orders AS (
    SELECT
        c.acquisition_channel,
        COUNT(DISTINCT c.customer_id) AS customers_acquired,
        COUNT(o.order_id) AS delivered_orders,
        ROUND(SUM(o.net_revenue_usd), 2) AS net_revenue_usd,
        ROUND(SUM(o.contribution_margin_usd), 2) AS contribution_margin_usd
    FROM dim_customers c
    LEFT JOIN fact_orders o
        ON c.customer_id = o.customer_id AND o.order_status = 'Delivered'
    GROUP BY c.acquisition_channel
),
channel_spend AS (
    SELECT
        acquisition_channel,
        ROUND(SUM(ad_spend_usd), 2) AS total_ad_spend_usd
    FROM fact_marketing_spend
    GROUP BY acquisition_channel
)
SELECT
    co.acquisition_channel,
    co.customers_acquired,
    co.delivered_orders,
    cs.total_ad_spend_usd,
    co.net_revenue_usd,
    ROUND(co.net_revenue_usd / NULLIF(cs.total_ad_spend_usd, 0), 2) AS roas_x,
    ROUND(cs.total_ad_spend_usd / NULLIF(co.customers_acquired, 0), 2) AS cac_usd,
    ROUND(co.contribution_margin_usd / NULLIF(co.customers_acquired, 0), 2) AS avg_ltv_margin_usd
FROM channel_orders co
JOIN channel_spend cs ON co.acquisition_channel = cs.acquisition_channel
ORDER BY roas_x DESC;

-- 3. RFM Customer Segmentation
WITH customer_rfm AS (
    SELECT
        customer_id,
        CAST(julianday('2026-12-01') - julianday(MAX(order_date)) AS INTEGER) AS recency_days,
        COUNT(order_id) AS frequency,
        ROUND(SUM(net_revenue_usd), 2) AS monetary_usd
    FROM fact_orders
    WHERE order_status = 'Delivered'
    GROUP BY customer_id
)
SELECT
    CASE
        WHEN frequency >= 5 AND recency_days <= 90 THEN 'Champions'
        WHEN frequency >= 3 AND recency_days <= 150 THEN 'Loyal Customers'
        WHEN recency_days <= 60 THEN 'Recent Buyers'
        WHEN recency_days > 240 THEN 'At Risk / Dormant'
        ELSE 'Potential Loyalists'
    END AS rfm_segment,
    COUNT(*) AS customer_count,
    ROUND(AVG(recency_days), 1) AS avg_recency_days,
    ROUND(AVG(frequency), 2) AS avg_orders,
    ROUND(SUM(monetary_usd), 2) AS segment_revenue_usd
FROM customer_rfm
GROUP BY rfm_segment
ORDER BY segment_revenue_usd DESC;

-- 4. Device Conversion / Order Share & Return Rate
SELECT
    device_type,
    COUNT(*) AS total_orders,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS order_share_pct,
    ROUND(SUM(CASE WHEN order_status = 'Returned' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS return_rate_pct,
    ROUND(SUM(CASE WHEN order_status = 'Delivered' THEN net_revenue_usd ELSE 0 END), 2) AS delivered_revenue_usd
FROM fact_orders
GROUP BY device_type
ORDER BY delivered_revenue_usd DESC;
