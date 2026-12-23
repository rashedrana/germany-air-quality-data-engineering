-- Q6: NO2 annual limit breaches.
-- EU annual limit for NO2 is 40 ug/m3. A station breaches when its annual
-- mean exceeds 40. The API publishes no daily-mean scope for NO2, so the
-- daily values behind this query are derived from the hourly scope in
-- the Silver layer (sql/transforms/04b_no2_daily_from_hourly.sql).
SELECT
    dd.year,
    ds.land,
    ds.station_name,
    ds.station_type,
    ROUND(AVG(f.value), 1) AS annual_mean_no2,
    (AVG(f.value) > 40)    AS breaches_eu_annual_limit
FROM gold.fact_measurements f
JOIN gold.dim_station   ds ON ds.station_key   = f.station_key
JOIN gold.dim_date      dd ON dd.date_key      = f.date_key
JOIN gold.dim_component dc ON dc.component_key = f.component_key
WHERE dc.component_code = 'NO2'
GROUP BY dd.year, ds.land, ds.station_name, ds.station_type
HAVING AVG(f.value) > 40
ORDER BY annual_mean_no2 DESC;
