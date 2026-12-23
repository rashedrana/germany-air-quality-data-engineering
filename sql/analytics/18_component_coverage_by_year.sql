-- Q18: Coverage matrix: which components and stations report in which
-- year. The data quality overview behind the dashboard source panel.
SELECT
    dd.year,
    dc.component_code,
    COUNT(DISTINCT f.station_key) AS stations_reporting,
    COUNT(*)                      AS measurements,
    MIN(dd.date)                  AS first_date,
    MAX(dd.date)                  AS last_date
FROM gold.fact_measurements f
JOIN gold.dim_date      dd ON dd.date_key      = f.date_key
JOIN gold.dim_component dc ON dc.component_key = f.component_key
GROUP BY dd.year, dc.component_code
ORDER BY dd.year, dc.component_code;
