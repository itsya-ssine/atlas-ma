import os
from collections.abc import Iterator

import psycopg
import pytest


@pytest.fixture(scope="session")
def warehouse() -> Iterator[psycopg.Connection]:
    """Connection to the PostGIS warehouse, configured by the WAREHOUSE_* variables."""
    try:
        conn = psycopg.connect(
            host=os.environ.get("WAREHOUSE_HOST", "localhost"),
            port=int(os.environ.get("WAREHOUSE_PORT", "5433")),
            dbname=os.environ.get("WAREHOUSE_DB", "atlas"),
            user=os.environ.get("WAREHOUSE_USER", "atlas"),
            password=os.environ.get("WAREHOUSE_PASSWORD", ""),
            connect_timeout=5,
        )
    except psycopg.OperationalError as exc:
        pytest.skip(f"PostGIS not reachable (start it with make up): {exc}")
    with conn:
        yield conn
