# Spark layer

`spark_gold_aggregates.py` is the PySpark version of the large-grain
aggregation step (monthly means per Land and station type, from Silver).
It runs in Spark local mode for development and unchanged on a cluster at
backfill scale.

Stage 4 status (15 December 2026): **run for real.** With a user space
Temurin Java 17 runtime and PySpark 3.5.6 in `.venv-spark` (see
`scripts/setup_stage4_env.sh`), the job ran under Spark local mode on
the full Silver layer: 3,794,443 rows in, 5,148 monthly aggregate rows
out, partitioned by year in `data/gold/spark_land_monthly/`.
Reconciled against the same aggregate in SQL and against
`pandas_fallback_aggregates.py`: identical keys, identical measurement
and exceedance counts, monthly means within 0.01 on every row. Full
record in `docs/stage4_run.md`. The pandas fallback stays for machines
without Java; it produces the identical table.
