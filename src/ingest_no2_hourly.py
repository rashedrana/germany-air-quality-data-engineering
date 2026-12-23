"""Stage 2 supplement: NO2 hourly ingestion (scope 2).

Why this exists (API quirk, verified live 2026-12-05 by probing every
scope for every core component): the UBA API publishes NO daily-mean scope
for NO2, O3 or CO. PM10, PM2.5 and SO2 have a daily average (scope 1);
ozone and CO have their regulatory daily product as the maximum 8 hour
mean (scope 5). NO2 has neither, so its daily means are derived in the
Silver layer from the hourly scope (sql/transforms/08_no2_daily_from_hourly.sql).

This module reuses the resumable chunk machinery of src/backfill.py with
its own chunk directory and manifest, so it checkpoints and resumes the
same way. One month of NO2 hourly data is about 287k rows / 16 MB JSON.

Usage: python -m src.ingest_no2_hourly [--years 2016,2017]
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import backfill
from src.config import BRONZE_DIR

HOURLY_SCOPE = 2
NO2 = {5: "NO2"}


def main(argv=None) -> dict:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--years", default=None)
    args = p.parse_args(argv)
    years = [int(y) for y in args.years.split(",")] if args.years else list(backfill.YEARS)
    return backfill.run(
        NO2, years,
        scopes_by_component={5: [HOURLY_SCOPE]},
        chunk_dir=BRONZE_DIR / "chunks_no2_hourly",
        raw_dir=BRONZE_DIR / "raw_json_no2_hourly",
        manifest_path=BRONZE_DIR / "stage2_no2_hourly_manifest.json",
    )


if __name__ == "__main__":
    main()
