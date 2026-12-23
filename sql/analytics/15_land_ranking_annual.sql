-- Q15: Land ranking by annual mean, with DENSE_RANK and the gap to the
-- cleanest Land in the same year (window MIN).
WITH land_year AS (
    SELECT
        dd.year,
        ds.land,
        ROUND(AVG(f.value), 1) AS annual_mean,
        COUNT(DISTINCT ds.station_key) AS stations
    FROM gold.fact_measurements f
    JOIN gold.dim_station   ds ON ds.station_key   = f.station_key
    JOIN gold.dim_date      dd ON dd.date_key      = f.date_key
    JOIN gold.dim_component dc ON dc.component_key = f.component_key
    WHERE dc.component_code = 'PM10'
    GROUP BY dd.year, ds.land
)
SELECT
    year, land, annual_mean, stations,
    DENSE_RANK() OVER (PARTITION BY year ORDER BY annual_mean DESC) AS land_rank,
    ROUND(annual_mean - MIN(annual_mean) OVER (PARTITION BY year), 1) AS gap_to_cleanest
FROM land_year
ORDER BY year, land_rank;
