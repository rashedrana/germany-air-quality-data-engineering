-- Q9: Lockdown comparison template: spring (March to May) mean per station
-- type, year over year. Built for the 2019 vs 2020 vs 2021 dashboard page.
-- Stage 1 loads 2023 only, so the multi-year comparison fills in after the
-- Stage 2 backfill; the query already runs on whatever years are loaded.
SELECT
    dd.year,
    ds.station_type,
    ROUND(AVG(f.value), 1) AS spring_mean,
    COUNT(*)               AS days_measured
FROM gold.fact_measurements f
JOIN gold.dim_station   ds ON ds.station_key   = f.station_key
JOIN gold.dim_date      dd ON dd.date_key      = f.date_key
JOIN gold.dim_component dc ON dc.component_key = f.component_key
WHERE dc.component_code IN ('PM10', 'NO2')
  AND dd.month BETWEEN 3 AND 5
GROUP BY dd.year, ds.station_type
ORDER BY dd.year, ds.station_type;
