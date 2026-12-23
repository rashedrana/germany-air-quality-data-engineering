-- Gold fact, second scope: ozone daily maximum of the 8 hour means
-- (scope_id 5, "Maximum eight hour average"). Kept apart from
-- fact_measurements (daily scope) so no analytics query can silently mix
-- scopes. Query 07 of the analytics bank reads this table.
CREATE OR REPLACE TABLE gold.fact_measurements_8h AS
SELECT
    dd.date_key,
    ds.station_key,
    dc.component_key,
    m.value,
    m.quality_index
FROM silver.measurements m
JOIN gold.dim_date      dd ON dd.date = m.measurement_date
JOIN gold.dim_station   ds ON ds.station_key = m.station_id
JOIN gold.dim_component dc ON dc.component_key = m.component_id
WHERE m.scope_id = 5;
