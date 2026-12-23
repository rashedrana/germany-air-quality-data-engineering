"""Stage 2 resumable backfill of the UBA Luftdaten API v4.

Pulls the six core components (PM10, PM2.5, NO2, O3, SO2, CO) at the daily
scope for 2016 to 2025, plus ozone at the 8 hour maximum scope, one calendar
month per API request (the chunking verified in Stage 1).

Resumability: every finished chunk is recorded in
data/bronze/stage2_manifest.json (component, scope, year, month, rows,
stations, file, status, attempts) and its parquet is written atomically
(tmp file, then rename). Re-running this module skips chunks whose manifest
entry is "done" and whose parquet still exists, so a VM restart or an
interrupted run resumes where it stopped instead of starting from zero.

Usage:
    python -m src.backfill                 # full Stage 2 range
    python -m src.backfill --components PM10,NO2 --years 2016,2017
    python -m src.backfill --retry-failed  # only chunks marked failed
"""
import argparse
import calendar
import gzip
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import API_BASE, BRONZE_DIR
from src.ingest_measures import flatten_measures

CHUNK_DIR = BRONZE_DIR / "chunks"
RAW_DIR = BRONZE_DIR / "raw_json_stage2"
MANIFEST_PATH = BRONZE_DIR / "stage2_manifest.json"

# component_id -> code (verified against /components/json, see data_source.md)
CORE_COMPONENTS = {1: "PM10", 9: "PM2", 5: "NO2", 3: "O3", 4: "SO2", 2: "CO"}
DAILY_SCOPE = 1
O3_8H_MAX_SCOPE = 5
YEARS = list(range(2016, 2026))
MAX_ATTEMPTS = 4


def load_manifest(manifest_path: Path = None) -> dict:
    path = manifest_path or MANIFEST_PATH
    if path.exists():
        return json.loads(path.read_text())
    return {"chunks": {}, "updated_at": None}


def save_manifest(manifest: dict, manifest_path: Path = None) -> None:
    path = manifest_path or MANIFEST_PATH
    manifest["updated_at"] = datetime.now(timezone.utc).isoformat()
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(manifest, indent=1))
    tmp.replace(path)


def chunk_key(component_id: int, scope_id: int, year: int, month: int) -> str:
    return f"c{component_id}_s{scope_id}_{year}-{month:02d}"


def chunk_jobs(components: dict, scopes_by_component: dict, years: list):
    for component_id, code in components.items():
        for scope_id in scopes_by_component[component_id]:
            for year in years:
                for month in range(1, 13):
                    yield component_id, code, scope_id, year, month


def fetch_month(component_id: int, scope_id: int, year: int, month: int) -> dict:
    last = calendar.monthrange(year, month)[1]
    params = {
        "component": component_id,
        "scope": scope_id,
        "date_from": f"{year}-{month:02d}-01",
        "date_to": f"{year}-{month:02d}-{last:02d}",
        "lang": "en",
    }
    resp = requests.get(f"{API_BASE}/measures/json", params=params, timeout=300)
    resp.raise_for_status()
    return resp.json()


def run(components: dict, years: list, retry_failed: bool = False,
        include_o3_8h: bool = True, scopes_by_component: dict = None,
        chunk_dir: Path = None, raw_dir: Path = None,
        manifest_path: Path = None) -> dict:
    chunk_dir = chunk_dir or CHUNK_DIR
    raw_dir = raw_dir or RAW_DIR
    chunk_dir.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)
    if scopes_by_component is None:
        scopes_by_component = {cid: [DAILY_SCOPE] for cid in components}
        if include_o3_8h and 3 in components:
            scopes_by_component[3] = [DAILY_SCOPE, O3_8H_MAX_SCOPE]

    manifest = load_manifest(manifest_path)
    chunks = manifest["chunks"]
    done = skipped = failed = 0
    for component_id, code, scope_id, year, month in chunk_jobs(
            components, scopes_by_component, years):
        key = chunk_key(component_id, scope_id, year, month)
        fname = f"{code.lower()}_s{scope_id}_{year}-{month:02d}.parquet"
        fpath = chunk_dir / fname
        entry = chunks.get(key)
        if entry and entry.get("status") == "done" and fpath.exists():
            skipped += 1
            continue
        if retry_failed and entry and entry.get("status") == "done":
            continue
        attempts = (entry or {}).get("attempts", 0)
        last_error = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            attempts += 1
            try:
                payload = fetch_month(component_id, scope_id, year, month)
                raw_path = raw_dir / f"{key}.json.gz"
                with gzip.open(raw_path, "wt") as fh:
                    json.dump(payload, fh)
                df = flatten_measures(payload, f"{year}-{month:02d}")
                if df.empty:
                    # The API genuinely returns no rows for some
                    # component/scope/month combinations (documented in
                    # docs/stage2_run.md). Write a typed empty parquet so
                    # downstream read_parquet globs keep a stable schema.
                    df = pd.DataFrame({
                        "station_id": pd.Series(dtype="int64"),
                        "date_start_raw": pd.Series(dtype="object"),
                        "component_id": pd.Series(dtype="int64"),
                        "scope_id": pd.Series(dtype="int64"),
                        "value": pd.Series(dtype="float64"),
                        "date_end_raw": pd.Series(dtype="object"),
                        "quality_index": pd.Series(dtype="float64"),
                        "source_chunk": pd.Series(dtype="object"),
                        "ingested_at": pd.Series(dtype="object"),
                    })
                tmp = fpath.with_suffix(".parquet.tmp")
                df.to_parquet(tmp, index=False)
                tmp.replace(fpath)
                chunks[key] = {
                    "component_id": component_id, "component_code": code,
                    "scope_id": scope_id, "year": year, "month": month,
                    "rows": int(len(df)),
                    "stations": int(df["station_id"].nunique()) if len(df) else 0,
                    "null_values": int(df["value"].isna().sum()) if len(df) else 0,
                    "file": fname, "status": "done", "attempts": attempts,
                    "finished_at": datetime.now(timezone.utc).isoformat(),
                }
                last_error = None
                break
            except Exception as exc:  # noqa: BLE001, record and retry any API failure
                last_error = f"{type(exc).__name__}: {exc}"
                wait = 5 * attempt
                print(f"chunk {key}: attempt {attempt} failed ({last_error}); "
                      f"retrying in {wait}s", flush=True)
                time.sleep(wait)
        if last_error is not None:
            chunks[key] = {
                "component_id": component_id, "component_code": code,
                "scope_id": scope_id, "year": year, "month": month,
                "rows": 0, "stations": 0, "null_values": 0, "file": fname,
                "status": "failed", "attempts": attempts, "error": last_error,
                "finished_at": datetime.now(timezone.utc).isoformat(),
            }
            failed += 1
            print(f"chunk {key}: FAILED after {MAX_ATTEMPTS} attempts: {last_error}",
                  flush=True)
        else:
            done += 1
            print(f"chunk {key}: {chunks[key]['rows']} rows, "
                  f"{chunks[key]['stations']} stations (done={done} skipped={skipped})",
                  flush=True)
        save_manifest(manifest, manifest_path)
        time.sleep(0.2)
    total_rows = sum(c["rows"] for c in chunks.values() if c.get("status") == "done")
    print(f"backfill pass complete: {done} new chunks, {skipped} skipped, "
          f"{failed} failed; manifest total bronze rows = {total_rows}")
    return {"new": done, "skipped": skipped, "failed": failed,
            "manifest_bronze_rows": total_rows}


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--components", default=None,
                   help="comma separated component codes, default all core six")
    p.add_argument("--years", default=None,
                   help="comma separated years, default 2016..2025")
    p.add_argument("--no-o3-8h", action="store_true",
                   help="skip the ozone 8 hour maximum scope")
    p.add_argument("--retry-failed", action="store_true")
    return p.parse_args(argv)


def main(argv=None) -> dict:
    args = parse_args(argv)
    if args.components:
        wanted = {c.strip().upper() for c in args.components.split(",")}
        components = {cid: code for cid, code in CORE_COMPONENTS.items()
                      if code.upper() in wanted or code.upper().replace("PM2", "PM2.5") in wanted}
        if not components:
            raise SystemExit(f"no matching components in {args.components}")
    else:
        components = dict(CORE_COMPONENTS)
    years = [int(y) for y in args.years.split(",")] if args.years else list(YEARS)
    return run(components, years, retry_failed=args.retry_failed,
               include_o3_8h=not args.no_o3_8h)


if __name__ == "__main__":
    main()
