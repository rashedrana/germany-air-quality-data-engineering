-- Q16: Same month, year over year: monthly national mean compared with the
-- same month one year earlier (LAG over a 12 row window in the CTE).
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
    LAG(monthly_mean, 12) OVER (ORDER BY year, month) AS same_month_last_year,
    ROUND(monthly_mean - LAG(monthly_mean, 12) OVER (ORDER BY year, month), 2) AS yoy_change
FROM monthly
ORDER BY year, month;
