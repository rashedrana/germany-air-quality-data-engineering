-- Q13: Stations breaching the EU PM10 rule: more than 35 days above
-- 50 ug/m3 in one year. HAVING filters the aggregated station years.
-- On the Stage 1 slice (2023) this correctly returns no rows: the worst
-- station recorded 7 exceedance days. In dirtier years (for example 2016
-- to 2018, loaded in Stage 2) breaching stations appear here.
SELECT
    dd.year,
    ds.station_name,
    ds.station_city,
    ds.land,
    ds.station_type,
    SUM(CASE WHEN f.value > 50 THEN 1 ELSE 0 END) AS exceedance_days
FROM gold.fact_measurements f
JOIN gold.dim_station   ds ON ds.station_key   = f.station_key
JOIN gold.dim_date      dd ON dd.date_key      = f.date_key
JOIN gold.dim_component dc ON dc.component_key = f.component_key
WHERE dc.component_code = 'PM10'
GROUP BY dd.year, ds.station_name, ds.station_city, ds.land, ds.station_type
HAVING SUM(CASE WHEN f.value > 50 THEN 1 ELSE 0 END) > 35
ORDER BY exceedance_days DESC;
