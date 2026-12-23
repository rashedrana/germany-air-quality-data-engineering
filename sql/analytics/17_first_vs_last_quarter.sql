-- Q17: Within year trend per Land: first quarter mean against last quarter
-- mean, built with two CTEs and a join (self comparison of aggregates).
WITH q1 AS (
    SELECT ds.land, dd.year, AVG(f.value) AS q1_mean
    FROM gold.fact_measurements f
    JOIN gold.dim_station ds ON ds.station_key = f.station_key
    JOIN gold.dim_date    dd ON dd.date_key    = f.date_key
    JOIN gold.dim_component dc ON dc.component_key = f.component_key
    WHERE dc.component_code = 'PM10' AND dd.quarter = 1
    GROUP BY ds.land, dd.year
),
q4 AS (
    SELECT ds.land, dd.year, AVG(f.value) AS q4_mean
    FROM gold.fact_measurements f
    JOIN gold.dim_station ds ON ds.station_key = f.station_key
    JOIN gold.dim_date    dd ON dd.date_key    = f.date_key
    JOIN gold.dim_component dc ON dc.component_key = f.component_key
    WHERE dc.component_code = 'PM10' AND dd.quarter = 4
    GROUP BY ds.land, dd.year
)
SELECT
    q1.land, q1.year,
    ROUND(q1.q1_mean, 1) AS q1_mean,
    ROUND(q4.q4_mean, 1) AS q4_mean,
    ROUND(q4.q4_mean - q1.q1_mean, 1) AS change_within_year
FROM q1
JOIN q4 ON q4.land = q1.land AND q4.year = q1.year
ORDER BY change_within_year;
