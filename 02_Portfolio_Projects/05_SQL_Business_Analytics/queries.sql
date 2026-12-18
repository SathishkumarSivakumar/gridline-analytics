-- Project 5: 15 Business Analytics SQL Queries (SaaS & B2B Revenue)

-- Q1: Executive MRR, ARR & Active Account Snapshot
SELECT
    COUNT(*) AS total_accounts,
    SUM(CASE WHEN status = 'Active' THEN 1 ELSE 0 END) AS active_accounts,
    SUM(CASE WHEN status = 'Churned' THEN 1 ELSE 0 END) AS churned_accounts,
    ROUND(SUM(CASE WHEN status = 'Active' THEN mrr_usd ELSE 0 END), 2) AS active_mrr_usd,
    ROUND(SUM(CASE WHEN status = 'Active' THEN mrr_usd ELSE 0 END) * 12, 2) AS active_arr_usd
FROM subscriptions;

-- Q2: Plan Tier Revenue Share & Churn Rate
SELECT
    plan_tier,
    COUNT(*) AS total_subs,
    SUM(CASE WHEN status = 'Active' THEN 1 ELSE 0 END) AS active_subs,
    ROUND(SUM(CASE WHEN status = 'Churned' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS churn_rate_pct,
    ROUND(SUM(CASE WHEN status = 'Active' THEN mrr_usd ELSE 0 END), 2) AS active_mrr_usd
FROM subscriptions
GROUP BY plan_tier
ORDER BY active_mrr_usd DESC;

-- Q3: Monthly Collected Revenue & MoM Growth % (CTE + LAG Window Function)
WITH monthly_rev AS (
    SELECT
        SUBSTR(invoice_date, 1, 7) AS year_month,
        COUNT(*) AS paid_invoices,
        ROUND(SUM(amount_usd), 2) AS collected_usd
    FROM invoices
    WHERE payment_status = 'Paid'
    GROUP BY SUBSTR(invoice_date, 1, 7)
)
SELECT
    year_month,
    paid_invoices,
    collected_usd,
    LAG(collected_usd) OVER (ORDER BY year_month) AS prev_month_usd,
    ROUND((collected_usd - LAG(collected_usd) OVER (ORDER BY year_month)) * 100.0
          / NULLIF(LAG(collected_usd) OVER (ORDER BY year_month), 0), 2) AS mom_growth_pct
FROM monthly_rev
ORDER BY year_month;

-- Q4: Running Cumulative Revenue by Month
WITH monthly_rev AS (
    SELECT
        SUBSTR(invoice_date, 1, 7) AS year_month,
        ROUND(SUM(amount_usd), 2) AS collected_usd
    FROM invoices
    WHERE payment_status = 'Paid'
    GROUP BY SUBSTR(invoice_date, 1, 7)
)
SELECT
    year_month,
    collected_usd,
    ROUND(SUM(collected_usd) OVER (ORDER BY year_month), 2) AS cumulative_revenue_usd
FROM monthly_rev
ORDER BY year_month;

-- Q5: Country Revenue Leaderboard & Rank
SELECT
    a.country,
    COUNT(DISTINCT a.account_id) AS accounts,
    ROUND(SUM(i.amount_usd), 2) AS total_paid_usd,
    RANK() OVER (ORDER BY SUM(i.amount_usd) DESC) AS revenue_rank
FROM accounts a
JOIN invoices i ON a.account_id = i.account_id
WHERE i.payment_status = 'Paid'
GROUP BY a.country
ORDER BY revenue_rank;

-- Q6: Acquisition Channel Efficiency (Active MRR & Retention)
SELECT
    a.acquisition_channel,
    COUNT(*) AS signups,
    SUM(CASE WHEN s.status = 'Active' THEN 1 ELSE 0 END) AS retained_accounts,
    ROUND(SUM(CASE WHEN s.status = 'Active' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS retention_rate_pct,
    ROUND(SUM(CASE WHEN s.status = 'Active' THEN s.mrr_usd ELSE 0 END), 2) AS active_mrr_usd
FROM accounts a
JOIN subscriptions s ON a.account_id = s.account_id
GROUP BY a.acquisition_channel
ORDER BY active_mrr_usd DESC;

-- Q7: Industry Revenue Concentration (Pareto / Share %)
WITH ind_rev AS (
    SELECT
        a.industry,
        ROUND(SUM(i.amount_usd), 2) AS paid_usd
    FROM accounts a
    JOIN invoices i ON a.account_id = i.account_id
    WHERE i.payment_status = 'Paid'
    GROUP BY a.industry
)
SELECT
    industry,
    paid_usd,
    ROUND(paid_usd * 100.0 / SUM(paid_usd) OVER (), 2) AS revenue_share_pct
FROM ind_rev
ORDER BY paid_usd DESC;

-- Q8: Failed & Pending Payment Leakage by Plan Tier
SELECT
    s.plan_tier,
    COUNT(i.invoice_id) AS at_risk_invoices,
    ROUND(SUM(i.amount_usd), 2) AS uncollected_usd
FROM invoices i
JOIN subscriptions s ON i.account_id = s.account_id
WHERE i.payment_status IN ('Failed', 'Pending')
GROUP BY s.plan_tier
ORDER BY uncollected_usd DESC;

-- Q9: Top 10 Highest Lifetime Value (LTV) Accounts
SELECT
    a.account_id,
    a.company_name,
    a.industry,
    s.plan_tier,
    s.status,
    COUNT(i.invoice_id) AS paid_months,
    ROUND(SUM(i.amount_usd), 2) AS lifetime_paid_usd
FROM accounts a
JOIN subscriptions s ON a.account_id = s.account_id
JOIN invoices i ON a.account_id = i.account_id
WHERE i.payment_status = 'Paid'
GROUP BY a.account_id, a.company_name, a.industry, s.plan_tier, s.status
ORDER BY lifetime_paid_usd DESC
LIMIT 10;

-- Q10: Support Ticket Volume & CSAT by Category
SELECT
    category,
    COUNT(*) AS ticket_count,
    ROUND(AVG(resolution_hours), 2) AS avg_resolution_hrs,
    ROUND(AVG(csat_score), 2) AS avg_csat_out_of_5
FROM support_tickets
GROUP BY category
ORDER BY ticket_count DESC;

-- Q11: Correlation Check - Churn Rate by Support CSAT Tier
WITH account_csat AS (
    SELECT
        account_id,
        AVG(csat_score) AS avg_csat,
        COUNT(*) AS ticket_count
    FROM support_tickets
    GROUP BY account_id
)
SELECT
    CASE
        WHEN ac.avg_csat IS NULL THEN 'No Support Tickets'
        WHEN ac.avg_csat < 3.0 THEN 'Low CSAT (<3.0)'
        WHEN ac.avg_csat < 4.0 THEN 'Medium CSAT (3.0-3.99)'
        ELSE 'High CSAT (4.0+)'
    END AS csat_band,
    COUNT(*) AS accounts,
    SUM(CASE WHEN s.status = 'Churned' THEN 1 ELSE 0 END) AS churned,
    ROUND(SUM(CASE WHEN s.status = 'Churned' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS churn_rate_pct
FROM subscriptions s
LEFT JOIN account_csat ac ON s.account_id = ac.account_id
GROUP BY csat_band
ORDER BY churn_rate_pct DESC;

-- Q12: Billing Cycle Retention Comparison (Monthly vs Annual)
SELECT
    billing_cycle,
    COUNT(*) AS total_subs,
    ROUND(AVG(mrr_usd), 2) AS avg_mrr_usd,
    ROUND(SUM(CASE WHEN status = 'Churned' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS churn_rate_pct
FROM subscriptions
GROUP BY billing_cycle;

-- Q13: Cohort Retention Summary by Signup Quarter
SELECT
    SUBSTR(a.signup_date, 1, 4) || '-Q' || ((CAST(SUBSTR(a.signup_date, 6, 2) AS INTEGER) - 1) / 3 + 1) AS signup_quarter,
    COUNT(*) AS cohort_size,
    SUM(CASE WHEN s.status = 'Active' THEN 1 ELSE 0 END) AS still_active,
    ROUND(SUM(CASE WHEN s.status = 'Active' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS retention_pct
FROM accounts a
JOIN subscriptions s ON a.account_id = s.account_id
GROUP BY signup_quarter
ORDER BY signup_quarter;

-- Q14: High-Value Churn Risk Watchlist (Active Growth/Scale with Low CSAT or Failed Invoice)
SELECT DISTINCT
    a.account_id,
    a.company_name,
    s.plan_tier,
    s.mrr_usd,
    ROUND(COALESCE(AVG(t.csat_score), 5.0), 2) AS avg_csat,
    SUM(CASE WHEN i.payment_status = 'Failed' THEN 1 ELSE 0 END) AS failed_invoices
FROM accounts a
JOIN subscriptions s ON a.account_id = s.account_id
LEFT JOIN support_tickets t ON a.account_id = t.account_id
LEFT JOIN invoices i ON a.account_id = i.account_id
WHERE s.status = 'Active' AND s.plan_tier IN ('Growth', 'Scale')
GROUP BY a.account_id, a.company_name, s.plan_tier, s.mrr_usd
HAVING avg_csat < 3.5 OR failed_invoices > 0
ORDER BY s.mrr_usd DESC;

-- Q15: Net Revenue Retention Proxy (Active MRR vs Total Historical Peak MRR)
SELECT
    ROUND(SUM(mrr_usd), 2) AS total_historical_mrr_usd,
    ROUND(SUM(CASE WHEN status = 'Active' THEN mrr_usd ELSE 0 END), 2) AS retained_mrr_usd,
    ROUND(SUM(CASE WHEN status = 'Churned' THEN mrr_usd ELSE 0 END), 2) AS churned_mrr_usd,
    ROUND(SUM(CASE WHEN status = 'Active' THEN mrr_usd ELSE 0 END) * 100.0 / SUM(mrr_usd), 2) AS gross_mrr_retention_pct
FROM subscriptions;
