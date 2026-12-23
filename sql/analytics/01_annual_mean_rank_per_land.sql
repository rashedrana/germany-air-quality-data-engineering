-- Q1: Annual mean per station, ranked inside each Land (window function RANK).
-- Answers: "Which stations have the worst annual air in each Land?"
WITH params AS (SELECT 'PM10' AS component_code)
SELECT
    dd.year,
    ds.land,
    ds.station_name,
    ds.station_type,
    ROUND(AVG(f.value), 1) AS annual_mean,
    COUNT(*)               AS days_measured,
    RANK() OVER (PARTITION BY dd.year, ds.land ORDER BY AVG(f.value) DESC) AS rank_in_land
FROM gold.fact_measurements f
JOIN gold.dim_station   ds ON ds.station_key   = f.station_key
JOIN gold.dim_date      dd ON dd.date_key      = f.date_key
JOIN gold.dim_component dc ON dc.component_key = f.component_key
JOIN params p ON dc.component_code = p.component_code
GROUP BY dd.year, ds.land, ds.station_name, ds.station_type
ORDER BY dd.year, ds.land, rank_in_land;
