-- Q4: The 10 worst stations per year by annual mean (ROW_NUMBER window).
WITH annual AS (
    SELECT
        dd.year,
        ds.station_name,
        ds.station_city,
        ds.land,
        ds.station_type,
        ROUND(AVG(f.value), 1) AS annual_mean,
        SUM(CASE WHEN f.value > 50 THEN 1 ELSE 0 END) AS exceedance_days,
        ROW_NUMBER() OVER (PARTITION BY dd.year ORDER BY AVG(f.value) DESC) AS rn
    FROM gold.fact_measurements f
    JOIN gold.dim_station   ds ON ds.station_key   = f.station_key
    JOIN gold.dim_date      dd ON dd.date_key      = f.date_key
    JOIN gold.dim_component dc ON dc.component_key = f.component_key
    WHERE dc.component_code = 'PM10'
    GROUP BY dd.year, ds.station_name, ds.station_city, ds.land, ds.station_type
)
SELECT * FROM annual WHERE rn <= 10 ORDER BY year, rn;
