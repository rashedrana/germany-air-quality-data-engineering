-- PostgreSQL variant of sql/transforms/04_dim_date.sql.
-- Gold dimension: calendar, generated from the Silver date range.
--
-- Dialect changes vs DuckDB:
-- * DuckDB builds the date series with unnest(generate_series(...)).
--   PostgreSQL generate_series() already returns one row per day, so
--   no unnest is needed.
-- * DuckDB strftime(d, '%Y%m%d') becomes to_char(d, 'YYYYMMDD'),
--   strftime(d, '%B') becomes to_char(d, 'Month') (trimmed, because
--   to_char pads month and weekday names with spaces), and
--   strftime(d, '%A') becomes to_char(d, 'Day').
-- * EXTRACT(year/month/day/quarter/isodow FROM d) is the same in
--   both dialects.

DROP TABLE IF EXISTS gold.dim_date;
CREATE TABLE gold.dim_date AS
SELECT
    CAST(to_char(d, 'YYYYMMDD') AS INTEGER) AS date_key,
    d                                       AS date,
    EXTRACT(year FROM d)                    AS year,
    EXTRACT(month FROM d)                   AS month,
    TRIM(to_char(d, 'Month'))               AS month_name,
    EXTRACT(day FROM d)                     AS day_of_month,
    EXTRACT(quarter FROM d)                 AS quarter,
    TRIM(to_char(d, 'Day'))                 AS weekday_name,
    (EXTRACT(isodow FROM d) >= 6)           AS is_weekend,
    CASE
        WHEN EXTRACT(month FROM d) IN (12, 1, 2) THEN 'winter'
        WHEN EXTRACT(month FROM d) IN (3, 4, 5)  THEN 'spring'
        WHEN EXTRACT(month FROM d) IN (6, 7, 8)  THEN 'summer'
        ELSE 'autumn'
    END                                     AS season
FROM generate_series(
    (SELECT MIN(measurement_date) FROM silver.measurements),
    (SELECT MAX(measurement_date) FROM silver.measurements),
    INTERVAL '1 day'
) AS d;
