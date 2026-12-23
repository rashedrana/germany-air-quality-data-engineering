-- Q2: PM10 exceedance days per Land and year.
-- EU daily limit for PM10 is 50 ug/m3; more than 35 exceedance days per year
-- at a station breaches the limit. Aggregated here per Land.
SELECT
    dd.year,
    ds.land,
    COUNT(DISTINCT ds.station_key)                              AS stations_reporting,
    SUM(CASE WHEN f.value > 50 THEN 1 ELSE 0 END)               AS total_exceedance_days,
    ROUND(AVG(CASE WHEN f.value > 50 THEN 1.0 ELSE 0 END) * 100, 2) AS pct_days_over_limit
FROM gold.fact_measurements f
JOIN gold.dim_station   ds ON ds.station_key   = f.station_key
JOIN gold.dim_date      dd ON dd.date_key      = f.date_key
JOIN gold.dim_component dc ON dc.component_key = f.component_key
WHERE dc.component_code = 'PM10'
GROUP BY dd.year, ds.land
ORDER BY total_exceedance_days DESC;
