import sys
from pathlib import Path

import duckdb
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import WAREHOUSE_DB


@pytest.fixture(scope="session")
def con():
    if not WAREHOUSE_DB.exists():
        pytest.skip(
            "built warehouse not present (data files are not in the repo); "
            "warehouse tests run locally after the Stage 2 build")
    connection = duckdb.connect(str(WAREHOUSE_DB), read_only=True)
    yield connection
    connection.close()
