"""Ingest reference metadata (stations, components, scopes, networks) from the
UBA Luftdaten API v4 into the Bronze layer as parquet files.

Bronze rule: store the API payload flattened, typed as strings, with no
business cleaning. All cleaning happens later, in SQL, in Silver and Gold.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import API_BASE, BRONZE_DIR

ENDPOINTS = ["stations", "components", "scopes", "networks", "stationtypes", "stationsettings"]


def fetch(endpoint: str) -> dict:
    url = f"{API_BASE}/{endpoint}/json"
    resp = requests.get(url, params={"lang": "en"}, timeout=120)
    resp.raise_for_status()
    return resp.json()


def flatten(payload: dict) -> pd.DataFrame:
    """UBA payloads are {indices: [...], data: {id: [values...]}} or a flat dict."""
    indices = payload.get("indices")
    data = payload.get("data")
    if data is None:  # components/scopes style: rows live at the top level
        data = {k: v for k, v in payload.items() if k.isdigit()}
    rows = list(data.values())
    df = pd.DataFrame(rows, columns=indices)
    df.columns = [c.strip().replace(" ", "_") for c in df.columns]
    return df


def main() -> dict:
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    counts = {}
    for ep in ENDPOINTS:
        df = flatten(fetch(ep))
        df["ingested_at"] = datetime.now(timezone.utc).isoformat()
        out = BRONZE_DIR / f"{ep}.parquet"
        df.to_parquet(out, index=False)
        counts[ep] = len(df)
        print(f"bronze {ep}: {len(df)} rows -> {out.name}")
    return counts


if __name__ == "__main__":
    main()
