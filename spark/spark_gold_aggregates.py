"""PySpark job: large-grain aggregates over the Silver layer.

Reads the Silver parquet (one row per station, component, day), joins the
station dimension, and writes monthly aggregates per Land and station type
to data/gold/spark_land_monthly/ as partitioned parquet. At the full
2016 to 2025 backfill this is the step that outgrows single-machine pandas,
which is why it is written in Spark and runs in local mode for development:

    spark-submit spark/spark_gold_aggregates.py
    # or: python spark/spark_gold_aggregates.py   (uses a local SparkSession)

Requires pyspark and a Java runtime. If Spark is unavailable, run
spark/pandas_fallback_aggregates.py, which produces the same aggregates.
"""
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    spark = (
        SparkSession.builder.appName("uba-gold-aggregates")
        .master("local[2]")
        .config("spark.driver.memory", "1g")
        .config("spark.sql.shuffle.partitions", "8")
        .getOrCreate()
    )
    silver = spark.read.parquet(str(ROOT / "data" / "silver" / "measurements.parquet"))
    stations = spark.read.parquet(str(ROOT / "data" / "gold" / "dim_station.parquet"))

    agg = (
        silver.join(stations, silver.station_id == stations.station_key, "inner")
        .withColumn("year", F.year("measurement_date"))
        .withColumn("month", F.month("measurement_date"))
        .groupBy("year", "month", "land", "station_type")
        .agg(
            F.round(F.avg("value"), 2).alias("monthly_mean"),
            F.count("*").alias("measurements"),
            F.sum(F.when(F.col("value") > 50, 1).otherwise(0)).alias("exceedance_days"),
        )
        .orderBy("year", "month", "land", "station_type")
    )
    out = str(ROOT / "data" / "gold" / "spark_land_monthly")
    agg.write.mode("overwrite").partitionBy("year").parquet(out)
    print(f"spark aggregates written: {agg.count()} rows -> {out}")
    spark.stop()


if __name__ == "__main__":
    main()
