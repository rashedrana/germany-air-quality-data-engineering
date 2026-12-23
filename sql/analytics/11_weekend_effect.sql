-- Q11: Weekend effect at traffic stations: how much cleaner is the air on
-- Saturdays and Sundays compared with working days?
SELECT
    dd.year,
    CASE WHEN dd.is_weekend THEN 'weekend' ELSE 'weekday' END AS day_kind,
    ROUND(AVG(f.value), 1) AS avg_pm10,
    COUNT(*)               AS days_measured
FROM gold.fact_measurements f
JOIN gold.dim_station   ds ON ds.station_key   = f.station_key
JOIN gold.dim_date      dd ON dd.date_key      = f.date_key
JOIN gold.dim_component dc ON dc.component_key = f.component_key
WHERE dc.component_code = 'PM10'
  AND ds.station_type = 'traffic'
GROUP BY dd.year, day_kind
ORDER BY dd.year, avg_pm10 DESC;
