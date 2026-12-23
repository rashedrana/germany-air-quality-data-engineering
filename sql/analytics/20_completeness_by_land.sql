-- Q20: Reporting completeness by Land: reported station days against the
-- possible station days (stations times days in scope), as a percentage.
WITH scope AS (
    SELECT COUNT(DISTINCT date) AS days_in_scope FROM gold.dim_date
),
per_land AS (
    SELECT
        ds.land,
        COUNT(DISTINCT ds.station_key) AS stations,
        COUNT(*)                       AS station_days_reported
    FROM gold.fact_measurements f
    JOIN gold.dim_station   ds ON ds.station_key   = f.station_key
    JOIN gold.dim_component dc ON dc.component_key = f.component_key
    WHERE dc.component_code = 'PM10'
    GROUP BY ds.land
)
SELECT
    p.land,
    p.stations,
    p.station_days_reported,
    p.stations * s.days_in_scope AS station_days_possible,
    ROUND(p.station_days_reported * 100.0 / (p.stations * s.days_in_scope), 1) AS pct_complete
FROM per_land p
CROSS JOIN scope s
ORDER BY pct_complete ASC;
