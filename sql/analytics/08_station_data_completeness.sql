-- Q8: Data completeness per station: how many days of the year did each
-- station actually report? A data quality view for the dashboard.
WITH expected AS (
    SELECT COUNT(DISTINCT date) AS days_in_scope FROM gold.dim_date
)
SELECT
    ds.station_name,
    ds.land,
    ds.station_type,
    COUNT(*) AS days_reported,
    (SELECT days_in_scope FROM expected) AS days_in_scope,
    ROUND(COUNT(*) * 100.0 / (SELECT days_in_scope FROM expected), 1) AS pct_complete
FROM gold.fact_measurements f
JOIN gold.dim_station   ds ON ds.station_key   = f.station_key
JOIN gold.dim_component dc ON dc.component_key = f.component_key
WHERE dc.component_code = 'PM10'
GROUP BY ds.station_name, ds.land, ds.station_type
ORDER BY pct_complete ASC;
