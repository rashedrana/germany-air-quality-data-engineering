-- Q10: Year over year change of the annual mean per station (LAG window).
WITH annual AS (
    SELECT
        ds.station_key,
        ds.station_name,
        ds.land,
        dd.year,
        ROUND(AVG(f.value), 1) AS annual_mean
    FROM gold.fact_measurements f
    JOIN gold.dim_station   ds ON ds.station_key   = f.station_key
    JOIN gold.dim_date      dd ON dd.date_key      = f.date_key
    JOIN gold.dim_component dc ON dc.component_key = f.component_key
    WHERE dc.component_code = 'PM10'
    GROUP BY ds.station_key, ds.station_name, ds.land, dd.year
)
SELECT
    station_name, land, year, annual_mean,
    ROUND(annual_mean - LAG(annual_mean) OVER (PARTITION BY station_key ORDER BY year), 1) AS change_vs_prev_year
FROM annual
ORDER BY station_name, year;
