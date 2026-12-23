-- Q22: Distribution per Land: median and 90th percentile of daily PM10
-- (quantile functions), which shows the tail that annual means hide.
SELECT
    ds.land,
    COUNT(*)                                            AS measurements,
    ROUND(AVG(f.value), 1)                              AS mean_pm10,
    ROUND(quantile_cont(f.value, 0.5), 1)               AS median_pm10,
    ROUND(quantile_cont(f.value, 0.9), 1)               AS p90_pm10,
    ROUND(MAX(f.value), 1)                              AS max_pm10
FROM gold.fact_measurements f
JOIN gold.dim_station   ds ON ds.station_key   = f.station_key
JOIN gold.dim_component dc ON dc.component_key = f.component_key
WHERE dc.component_code = 'PM10'
GROUP BY ds.land
ORDER BY p90_pm10 DESC;
