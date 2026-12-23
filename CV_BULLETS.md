# CV bullets: Germany Air Quality Data Engineering

Verified numbers only, checked 22 December 2026 against the warehouse
and the stage run records in docs/. Live dashboard:
https://rashedrana.github.io/dashboards/germany-air-quality/
Repository: https://github.com/rashedrana/germany-air-quality-data-engineering

## Full version

- Built an end to end data engineering pipeline on the official German
  air quality API (Umweltbundesamt): Python ingestion of 38.7 million
  Bronze rows, including 34.8 million hourly NO2 rows, into 5,215,840
  Gold fact rows from 512 stations, 2016 to 2025.
- Modelled a medallion warehouse (Bronze, Silver, Gold) with a star
  schema in DuckDB and PostgreSQL, every transform written as
  versioned SQL files, verified with 110 reconciliation checks and
  0 mismatches.
- Wrote a 22 query pure SQL analytics bank (CTEs, window functions,
  exceedance day counting, year over year comparisons, EU limit
  checks) plus dbt models with tests, all green.
- Orchestrated the pipeline with Apache Airflow (recorded DAG run,
  all 6 tasks success) and added a PySpark aggregation job reconciled
  identical against SQL. Docker Compose stack validated (not run in
  the build VM, which has no Docker). pytest throughout, GitHub
  Actions CI on the repository.
- Delivered a Power BI dashboard on the Gold star schema answering 20
  regulatory and public health questions: NO2 annual mean down from
  25.0 to 15.2 ug/m3, EU limit breaches down from 65 station-years in
  2016 to 0 in 2024 and 2025.

## One line version

Germany air quality data engineering flagship: UBA API to medallion
warehouse (5.2 million Gold rows, 512 stations, SQL transforms and a
22 query analytics bank, dbt, Airflow, PySpark, PostgreSQL) with a
20 question Power BI dashboard.
