-- Gold dimension: calendar, generated from the Silver date range.
CREATE OR REPLACE TABLE gold.dim_date AS
SELECT
    CAST(strftime(d, '%Y%m%d') AS INTEGER) AS date_key,
    d                                      AS date,
    EXTRACT(year FROM d)                   AS year,
    EXTRACT(month FROM d)                  AS month,
    strftime(d, '%B')                      AS month_name,
    EXTRACT(day FROM d)                    AS day_of_month,
    EXTRACT(quarter FROM d)                AS quarter,
    strftime(d, '%A')                      AS weekday_name,
    (EXTRACT(isodow FROM d) >= 6)          AS is_weekend,
    CASE
        WHEN EXTRACT(month FROM d) IN (12, 1, 2) THEN 'winter'
        WHEN EXTRACT(month FROM d) IN (3, 4, 5)  THEN 'spring'
        WHEN EXTRACT(month FROM d) IN (6, 7, 8)  THEN 'summer'
        ELSE 'autumn'
    END                                    AS season
FROM (
    SELECT unnest(generate_series(
        (SELECT MIN(measurement_date) FROM silver.measurements),
        (SELECT MAX(measurement_date) FROM silver.measurements),
        INTERVAL 1 DAY)) AS d
);
