-- Q12: Seasonal pattern per station type (winter heating season against
-- summer), using the season attribute of the date dimension.
SELECT
    dd.year,
    dd.season,
    ds.station_type,
    ROUND(AVG(f.value), 1) AS avg_pm10,
    ROUND(MAX(f.value), 1) AS max_daily_pm10
FROM gold.fact_measurements f
JOIN gold.dim_station   ds ON ds.station_key   = f.station_key
JOIN gold.dim_date      dd ON dd.date_key      = f.date_key
JOIN gold.dim_component dc ON dc.component_key = f.component_key
WHERE dc.component_code = 'PM10'
GROUP BY dd.year, dd.season, ds.station_type
ORDER BY dd.year,
         CASE dd.season WHEN 'winter' THEN 1 WHEN 'spring' THEN 2
                        WHEN 'summer' THEN 3 ELSE 4 END,
         avg_pm10 DESC;
