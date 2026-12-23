-- Q21: Do traffic and background stations move together? Monthly means of
-- both series joined on the month, then a correlation coefficient over the
-- paired series (advanced aggregation with CORR).
WITH monthly AS (
    SELECT
        dd.year,
        dd.month,
        AVG(CASE WHEN ds.station_type = 'traffic'    THEN f.value END) AS traffic_mean,
        AVG(CASE WHEN ds.station_type = 'background' THEN f.value END) AS background_mean
    FROM gold.fact_measurements f
    JOIN gold.dim_station   ds ON ds.station_key   = f.station_key
    JOIN gold.dim_date      dd ON dd.date_key      = f.date_key
    JOIN gold.dim_component dc ON dc.component_key = f.component_key
    WHERE dc.component_code = 'PM10'
    GROUP BY dd.year, dd.month
)
SELECT
    COUNT(*)                                   AS months_paired,
    ROUND(CORR(traffic_mean, background_mean), 3) AS correlation_traffic_background,
    ROUND(AVG(traffic_mean - background_mean), 1) AS avg_traffic_premium
FROM monthly;
