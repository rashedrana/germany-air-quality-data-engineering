"""Fresh checkout smoke test, the test CI runs.

The warehouse tests in test_warehouse.py assert against the built Stage 2
warehouse, whose data files are not in the repository, so they cannot run
on a fresh clone. This test builds a tiny synthetic Bronze slice in a
temporary folder and runs the real SQL transforms over it, which proves
the transform chain works end to end without the live UBA API or the
full backfill data.
"""
import sys
from pathlib import Path

import duckdb
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import transform
from src.config import SLICE_YEAR


def write_bronze(bronze_dir):
    bronze_dir.mkdir(parents=True)
    pd.DataFrame([{
        "station_id": 1, "station_code": "DEXX001",
        "station_name": "Test Station", "station_city": "Teststadt",
        "network_code": "XX", "network_name": "Testland",
        "station_type_name": "traffic", "station_setting_short_name": "urban",
        "station_longitude": "11.0", "station_latitude": "49.5",
        "station_zip_code": "91056", "station_active_from": "2020-01-01",
        "station_active_to": "",
    }]).to_parquet(bronze_dir / "stations.parquet", index=False)
    pd.DataFrame([{
        "component_id": 1, "component_code": "PM10",
        "component_symbol": "PM10", "component_unit": "ug/m3",
        "component_name": "Particulate matter 10",
    }]).to_parquet(bronze_dir / "components.parquet", index=False)
    pd.DataFrame([
        {"station_id": 1, "component_id": 1, "scope_id": 1,
         "date_start_raw": f"{SLICE_YEAR}-01-01", "value": 12.5,
         "quality_index": 1, "source_chunk": "smoke",
         "ingested_at": f"{SLICE_YEAR}-01-02 00:00:00"},
        {"station_id": 1, "component_id": 1, "scope_id": 1,
         "date_start_raw": f"{SLICE_YEAR}-01-02", "value": 60.0,
         "quality_index": 1, "source_chunk": "smoke",
         "ingested_at": f"{SLICE_YEAR}-01-03 00:00:00"},
        # A null value row, which Silver must drop.
        {"station_id": 1, "component_id": 1, "scope_id": 1,
         "date_start_raw": f"{SLICE_YEAR}-01-03", "value": None,
         "quality_index": 1, "source_chunk": "smoke",
         "ingested_at": f"{SLICE_YEAR}-01-04 00:00:00"},
    ]).to_parquet(bronze_dir / f"measures_pm10_{SLICE_YEAR}.parquet", index=False)


def test_transform_chain_on_synthetic_slice(tmp_path):
    bronze_dir = tmp_path / "bronze"
    write_bronze(bronze_dir)
    counts = transform.run(
        bronze_dir=bronze_dir,
        warehouse_db=tmp_path / "warehouse" / "air_quality.duckdb",
        silver_dir=tmp_path / "silver",
        gold_dir=tmp_path / "gold",
    )
    assert counts["silver.measurements"] == 2
    assert counts["gold.dim_station"] == 1
    assert counts["gold.dim_component"] == 1
    assert counts["gold.fact_measurements"] == 2
    assert counts["gold.fact_measurements_8h"] == 0

    con = duckdb.connect(
        str(tmp_path / "warehouse" / "air_quality.duckdb"), read_only=True)
    values = [row[0] for row in con.execute(
        "SELECT value FROM gold.fact_measurements ORDER BY date_key").fetchall()]
    con.close()
    assert values == [12.5, 60.0]
