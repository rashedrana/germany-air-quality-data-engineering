-- Q14: The worst pollution days in the country: national daily mean ranked
-- with RANK, top 20 days (inversion weather episodes show up here).
WITH daily AS (
    SELECT
        dd.date,
        ROUND(AVG(f.value), 1) AS national_mean,
        SUM(CASE WHEN f.value > 50 THEN 1 ELSE 0 END) AS stations_over_limit,
        RANK() OVER (ORDER BY AVG(f.value) DESC) AS rnk
    FROM gold.fact_measurements f
    JOIN gold.dim_date      dd ON dd.date_key      = f.date_key
    JOIN gold.dim_component dc ON dc.component_key = f.component_key
    WHERE dc.component_code = 'PM10'
    GROUP BY dd.date
)
SELECT * FROM daily WHERE rnk <= 20 ORDER BY national_mean DESC;
