-- Project 3: HR Analytics SQL Queries

-- 1. Headcount & Attrition Overview
SELECT
    COUNT(*) AS total_employees_tracked,
    SUM(CASE WHEN attrition_flag = 0 THEN 1 ELSE 0 END) AS active_headcount,
    SUM(attrition_flag) AS total_leavers,
    ROUND(SUM(attrition_flag) * 100.0 / COUNT(*), 2) AS attrition_rate_pct,
    ROUND(AVG(annual_salary_usd), 0) AS avg_salary_usd,
    ROUND(AVG(tenure_years), 2) AS avg_tenure_years
FROM hr_employees;

-- 2. Attrition by Department & Average Engagement
SELECT
    e.department,
    COUNT(*) AS headcount,
    SUM(e.attrition_flag) AS leavers,
    ROUND(SUM(e.attrition_flag) * 100.0 / COUNT(*), 2) AS attrition_rate_pct,
    ROUND(AVG(e.annual_salary_usd), 0) AS avg_salary_usd,
    ROUND(AVG(p.engagement_score), 2) AS avg_engagement_1_to_5
FROM hr_employees e
JOIN hr_performance_surveys p ON e.employee_id = p.employee_id
GROUP BY e.department
ORDER BY attrition_rate_pct DESC;

-- 3. Overtime vs Attrition Risk Analysis
SELECT
    CASE
        WHEN avg_overtime_hrs_month = 0 THEN '0 hrs (No Overtime)'
        WHEN avg_overtime_hrs_month <= 12 THEN '1-12 hrs (Moderate)'
        ELSE '20+ hrs (High Burnout Risk)'
    END AS overtime_band,
    COUNT(*) AS employees,
    SUM(attrition_flag) AS leavers,
    ROUND(SUM(attrition_flag) * 100.0 / COUNT(*), 2) AS attrition_rate_pct
FROM hr_employees
GROUP BY overtime_band
ORDER BY attrition_rate_pct DESC;

-- 4. Engagement Score vs Attrition & Performance
SELECT
    p.engagement_score,
    COUNT(*) AS employees,
    SUM(e.attrition_flag) AS leavers,
    ROUND(SUM(e.attrition_flag) * 100.0 / COUNT(*), 2) AS attrition_rate_pct,
    ROUND(AVG(p.years_since_last_promotion), 2) AS avg_yrs_since_promo
FROM hr_employees e
JOIN hr_performance_surveys p ON e.employee_id = p.employee_id
GROUP BY p.engagement_score
ORDER BY p.engagement_score;

-- 5. Top Attrition Reasons
SELECT
    attrition_reason,
    COUNT(*) AS leaver_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS pct_of_leavers
FROM hr_employees
WHERE attrition_flag = 1
GROUP BY attrition_reason
ORDER BY leaver_count DESC;
