from collections.abc import Iterator

import psycopg
import pytest

from atlas_ma.warehouse import connect


@pytest.fixture(scope="session")
def warehouse() -> Iterator[psycopg.Connection]:
    """Connection to the PostGIS warehouse, configured by the WAREHOUSE_* variables."""
    try:
        conn = connect()
    except psycopg.OperationalError as exc:
        pytest.skip(f"PostGIS not reachable (start it with make up): {exc}")
    with conn:
        yield conn
