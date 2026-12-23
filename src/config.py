"""Central configuration for the UBA air quality pipeline."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
BRONZE_DIR = DATA_DIR / "bronze"
SILVER_DIR = DATA_DIR / "silver"
GOLD_DIR = DATA_DIR / "gold"
WAREHOUSE_DIR = PROJECT_ROOT / "warehouse"
WAREHOUSE_DB = WAREHOUSE_DIR / "air_quality.duckdb"
SQL_DIR = PROJECT_ROOT / "sql"

API_BASE = "https://luftdaten.umweltbundesamt.de/api/air-data/v4"

# Stage 1 slice: PM10 (component 1), daily average (scope 1), calendar year 2023.
SLICE_COMPONENT_ID = 1
SLICE_COMPONENT_CODE = "PM10"
SLICE_SCOPE_ID = 1
SLICE_YEAR = 2023
