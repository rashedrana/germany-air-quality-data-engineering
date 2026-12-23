-- Q19: Hotspot months: Land and month combinations with the most PM10
-- exceedance days, ranked across the whole warehouse.
WITH monthly AS (
    SELECT
        ds.land,
        dd.year,
        dd.month,
        SUM(CASE WHEN f.value > 50 THEN 1 ELSE 0 END) AS exceedance_days,
        ROUND(AVG(f.value), 1) AS monthly_mean
    FROM gold.fact_measurements f
    JOIN gold.dim_station   ds ON ds.station_key   = f.station_key
    JOIN gold.dim_date      dd ON dd.date_key      = f.date_key
    JOIN gold.dim_component dc ON dc.component_key = f.component_key
    WHERE dc.component_code = 'PM10'
    GROUP BY ds.land, dd.year, dd.month
)
SELECT *,
       RANK() OVER (ORDER BY exceedance_days DESC) AS hotspot_rank
FROM monthly
ORDER BY exceedance_days DESC
LIMIT 20;
