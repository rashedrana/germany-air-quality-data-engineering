-- Q3: National monthly trend with previous-month change and a 3 month
-- moving average (window functions LAG and AVG OVER).
WITH monthly AS (
    SELECT
        dd.year,
        dd.month,
        ROUND(AVG(f.value), 2) AS monthly_mean
    FROM gold.fact_measurements f
    JOIN gold.dim_date      dd ON dd.date_key      = f.date_key
    JOIN gold.dim_component dc ON dc.component_key = f.component_key
    WHERE dc.component_code = 'PM10'
    GROUP BY dd.year, dd.month
)
SELECT
    year, month, monthly_mean,
    ROUND(monthly_mean - LAG(monthly_mean) OVER (ORDER BY year, month), 2) AS change_vs_prev_month,
    ROUND(AVG(monthly_mean) OVER (ORDER BY year, month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS moving_avg_3m
FROM monthly
ORDER BY year, month;
