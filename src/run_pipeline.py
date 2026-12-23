"""End-to-end Stage 1 pipeline: ingest metadata, ingest measures, transform.

Usage: python -m src.run_pipeline
The same three steps are orchestrated by the Airflow DAG in
airflow/dags/uba_air_quality_dag.py for scheduled runs.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import ingest_measures, ingest_metadata, transform


def main() -> dict:
    manifest = {}
    manifest["metadata_rows"] = ingest_metadata.main()
    manifest["bronze_measure_rows"] = ingest_measures.main()
    manifest["warehouse_rows"] = transform.run()
    out = Path(__file__).resolve().parents[1] / "docs" / "stage1_manifest.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2))
    print(f"manifest written to {out}")
    return manifest


if __name__ == "__main__":
    main()
