"""Pandas fallback for spark_gold_aggregates.py.

Produces the same monthly aggregates (per year, month, Land, station type)
from the Silver parquet when Spark or a Java runtime is not available.
Used in Stage 1 in this VM: no Java runtime is installed, so PySpark cannot
start a SparkSession here. The fallback output is verified row by row
against the SQL analytics layer in the Stage 1 run notes.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    silver = pd.read_parquet(ROOT / "data" / "silver" / "measurements.parquet")
    stations = pd.read_parquet(ROOT / "data" / "gold" / "dim_station.parquet")
    df = silver.merge(stations, left_on="station_id", right_on="station_key", how="inner")
    df["year"] = pd.to_datetime(df["measurement_date"]).dt.year
    df["month"] = pd.to_datetime(df["measurement_date"]).dt.month
    df["is_exceedance"] = (df["value"] > 50).astype(int)
    agg = (
        df.groupby(["year", "month", "land", "station_type"])
        .agg(monthly_mean=("value", "mean"), measurements=("value", "size"),
             exceedance_days=("is_exceedance", "sum"))
        .reset_index()
    )
    agg["monthly_mean"] = agg["monthly_mean"].round(2)
    out = ROOT / "data" / "gold" / "spark_land_monthly_fallback.parquet"
    agg.to_parquet(out, index=False)
    print(f"fallback aggregates written: {len(agg)} rows -> {out.name}")
    return len(agg)


if __name__ == "__main__":
    main()
