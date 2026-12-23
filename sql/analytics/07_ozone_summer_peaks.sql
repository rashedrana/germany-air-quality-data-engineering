-- Q7: Ozone summer peaks by station setting (rural vs urban).
-- Ozone forms in sunshine, so rural background stations often peak higher
-- than city stations. Ozone is analysed on the 8 hour maximum scope,
-- which lives in gold.fact_measurements_8h (loaded in Stage 2).
SELECT
    dd.year,
    ds.station_setting,
    COUNT(DISTINCT ds.station_key) AS stations,
    ROUND(AVG(f.value), 1)         AS avg_daily_max_8h,
    ROUND(MAX(f.value), 1)         AS highest_daily_max_8h
FROM gold.fact_measurements_8h f
JOIN gold.dim_station   ds ON ds.station_key   = f.station_key
JOIN gold.dim_date      dd ON dd.date_key      = f.date_key
JOIN gold.dim_component dc ON dc.component_key = f.component_key
WHERE dc.component_code = 'O3'
  AND dd.season = 'summer'
GROUP BY dd.year, ds.station_setting
ORDER BY dd.year, avg_daily_max_8h DESC;
