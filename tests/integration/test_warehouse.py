import psycopg
import pytest

pytestmark = pytest.mark.integration


def test_postgis_extension_installed(warehouse: psycopg.Connection) -> None:
    row = warehouse.execute("select postgis_version()").fetchone()
    assert row is not None
    assert row[0].startswith("3.")


@pytest.mark.parametrize("schema", ["raw", "staging", "intermediate", "marts"])
def test_layer_schema_exists(warehouse: psycopg.Connection, schema: str) -> None:
    row = warehouse.execute(
        "select 1 from information_schema.schemata where schema_name = %s", (schema,)
    ).fetchone()
    assert row is not None, f"schema {schema!r} missing: did docker/postgis/initdb run?"


def test_geometry_round_trip_in_4326(warehouse: psycopg.Connection) -> None:
    row = warehouse.execute(
        "select st_srid(g), st_astext(g)"
        " from (select st_setsrid(st_makepoint(-7.59, 33.57), 4326) as g) as t"
    ).fetchone()
    assert row == (4326, "POINT(-7.59 33.57)")
