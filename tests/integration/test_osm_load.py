from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest

from atlas_ma.osm.load import load_osm

pytestmark = pytest.mark.integration

FIXTURE = Path(__file__).parents[1] / "fixtures" / "osm" / "mini.osm"
SHA = "0" * 64


@pytest.fixture
def loaded(warehouse: psycopg.Connection) -> Iterator[psycopg.Connection]:
    """Load the fixture twice, then remove its rows so the dev warehouse stays clean."""
    try:
        load_osm(warehouse, FIXTURE, SHA)
        load_osm(warehouse, FIXTURE, SHA)
        yield warehouse
    finally:
        warehouse.rollback()
        for table in ("raw.osm_features", "raw.osm_boundaries"):
            warehouse.execute(f"delete from {table} where source_file = %s", (FIXTURE.name,))
        warehouse.commit()


def count(conn: psycopg.Connection, table: str) -> int:
    row = conn.execute(
        f"select count(*) from {table} where source_file = %s", (FIXTURE.name,)
    ).fetchone()
    assert row is not None
    return row[0]


def test_reload_is_idempotent(loaded: psycopg.Connection) -> None:
    assert count(loaded, "raw.osm_features") == 7
    assert count(loaded, "raw.osm_boundaries") == 1


def test_geometries_are_valid_4326(loaded: psycopg.Connection) -> None:
    rows = loaded.execute(
        "select distinct st_srid(geom), st_isvalid(geom) from raw.osm_features"
        " where source_file = %s",
        (FIXTURE.name,),
    ).fetchall()
    assert rows == [(4326, True)]


def test_tags_are_jsonb(loaded: psycopg.Connection) -> None:
    row = loaded.execute(
        "select tags->>'population' from raw.osm_features"
        " where source_file = %s and osm_type = 'n' and osm_id = 4",
        (FIXTURE.name,),
    ).fetchone()
    assert row == ("12000",)
