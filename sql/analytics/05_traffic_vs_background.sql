-- Q5: Traffic stations vs background stations vs industry stations.
-- Answers the dashboard question: "How much worse is the air at the roadside?"
WITH params AS (SELECT 'PM10' AS component_code, 50.0 AS daily_limit)
SELECT
    dd.year,
    ds.station_type,
    COUNT(DISTINCT ds.station_key) AS stations,
    ROUND(AVG(f.value), 1)         AS avg_value,
    SUM(CASE WHEN f.value > p.daily_limit THEN 1 ELSE 0 END) AS exceedance_days
FROM gold.fact_measurements f
JOIN gold.dim_station   ds ON ds.station_key   = f.station_key
JOIN gold.dim_date      dd ON dd.date_key      = f.date_key
JOIN gold.dim_component dc ON dc.component_key = f.component_key
JOIN params p ON dc.component_code = p.component_code
GROUP BY dd.year, ds.station_type
ORDER BY dd.year, avg_value DESC;
