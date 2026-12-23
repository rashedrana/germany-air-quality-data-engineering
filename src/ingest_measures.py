"""Ingest daily measures from the UBA Luftdaten API v4 into Bronze.

Chunking strategy (verified live on 2026-12-04, see data_source.md):
the measures endpoint accepts a date range and returns ALL stations in one
response. One calendar month of PM10 daily data is about 11,600 rows and
about 0.7 MB of JSON, returned in a few seconds, so the pipeline pulls one
month per request. No pagination parameter exists and none was needed.
Raw JSON responses are kept on disk (gitignored) and flattened to parquet.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import API_BASE, BRONZE_DIR, SLICE_COMPONENT_ID, SLICE_SCOPE_ID, SLICE_YEAR

RAW_DIR = BRONZE_DIR / "raw_json"


def month_chunks(year: int):
    for month in range(1, 13):
        start = f"{year}-{month:02d}-01"
        end_month = month % 12 + 1
        end_year = year + (1 if month == 12 else 0)
        end = f"{end_year}-{end_month:02d}-01"  # exclusive in our loop logic below
        # API date_to is inclusive; last day of month:
        import calendar
        last = calendar.monthrange(year, month)[1]
        end = f"{year}-{month:02d}-{last:02d}"
        yield month, start, end


def fetch_month(year: int, month: int, start: str, end: str) -> dict:
    url = f"{API_BASE}/measures/json"
    params = {
        "component": SLICE_COMPONENT_ID,
        "scope": SLICE_SCOPE_ID,
        "date_from": start,
        "date_to": end,
        "lang": "en",
    }
    resp = requests.get(url, params=params, timeout=300)
    resp.raise_for_status()
    return resp.json()


def flatten_measures(payload: dict, chunk_label: str) -> pd.DataFrame:
    """data = {station_id: {date_start: [component_id, scope_id, value, date_end, quality_index]}}"""
    records = []
    ingested = datetime.now(timezone.utc).isoformat()
    for station_id, by_date in payload.get("data", {}).items():
        for date_start, vals in by_date.items():
            records.append(
                {
                    "station_id": int(station_id),
                    "date_start_raw": date_start,
                    "component_id": vals[0],
                    "scope_id": vals[1],
                    "value": vals[2],
                    "date_end_raw": vals[3],
                    "quality_index": vals[4],
                    "source_chunk": chunk_label,
                    "ingested_at": ingested,
                }
            )
    return pd.DataFrame(records)


def main(year: int = SLICE_YEAR) -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    frames = []
    for month, start, end in month_chunks(year):
        label = f"{year}-{month:02d}"
        payload = fetch_month(year, month, start, end)
        (RAW_DIR / f"measures_{label}.json").write_text(json.dumps(payload))
        df = flatten_measures(payload, label)
        frames.append(df)
        print(f"bronze chunk {label}: {len(df)} rows, {df['station_id'].nunique()} stations")
    bronze = pd.concat(frames, ignore_index=True)
    out = BRONZE_DIR / f"measures_pm10_{year}.parquet"
    bronze.to_parquet(out, index=False)
    print(f"bronze measures total: {len(bronze)} rows -> {out.name}")
    return len(bronze)


if __name__ == "__main__":
    yr = int(sys.argv[1]) if len(sys.argv) > 1 else SLICE_YEAR
    main(yr)
