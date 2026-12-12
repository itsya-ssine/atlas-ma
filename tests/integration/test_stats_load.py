from collections.abc import Iterator
from pathlib import Path

import openpyxl
import psycopg
import pytest

from atlas_ma.stats.hcp import PopulationRow
from atlas_ma.stats.load import (
    HCP_POPULATION,
    ONDA_TRAFFIC,
    TOURISM_NUITEES,
    RawTable,
    load_tourism,
    replace_rows,
)
from atlas_ma.stats.onda import AirportTraffic

pytestmark = pytest.mark.integration

SOURCE_FILE = "test-fixture_2000-01-01_000000000000.xlsx"
SHA = "0" * 64
TABLES = (HCP_POPULATION, ONDA_TRAFFIC, TOURISM_NUITEES)

HCP_ROWS = [
    PopulationRow("national", "total", None, None, None, "Ensemble", 9, 1, 10, 3, False),
    PopulationRow("region", "total", "10", "10", None, "Région X", 9, 1, 10, 3, False),
    PopulationRow("commune", "total", "102610501", "10", "10261", "Commune Y", 9, 1, 10, 3, True),
]
ONDA_ROWS = [
    AirportTraffic("FES", 2025, 100, False, 2025),
    AirportTraffic("Es-smara", 2025, None, False, 2025),
    AirportTraffic("TOTAL", 2025, 100, True, 2025),
]


@pytest.fixture
def warehouse_clean(warehouse: psycopg.Connection) -> Iterator[psycopg.Connection]:
    """Yield the warehouse, then remove the fixture rows so the dev warehouse stays clean."""
    try:
        yield warehouse
    finally:
        warehouse.rollback()
        for table in TABLES:
            if warehouse.execute("select to_regclass(%s)", (table.name,)).fetchone() != (None,):
                warehouse.execute(
                    f"delete from {table.name} where source_file = %s", (SOURCE_FILE,)
                )
        warehouse.commit()


def rows(conn: psycopg.Connection, table: RawTable) -> list[tuple]:
    cols = ", ".join(table.columns)
    return conn.execute(
        f"select {cols} from {table.name} where source_file = %s order by {cols}", (SOURCE_FILE,)
    ).fetchall()


@pytest.mark.parametrize(
    ("table", "records"), [(HCP_POPULATION, HCP_ROWS), (ONDA_TRAFFIC, ONDA_ROWS)]
)
def test_reload_is_idempotent(
    warehouse_clean: psycopg.Connection, table: RawTable, records: list
) -> None:
    assert replace_rows(warehouse_clean, table, records, SOURCE_FILE, SHA) == len(records)
    first = rows(warehouse_clean, table)
    assert replace_rows(warehouse_clean, table, records, SOURCE_FILE, SHA) == len(records)

    assert rows(warehouse_clean, table) == first
    assert len(first) == len(records)


def test_duplicate_key_in_one_file_is_rejected(warehouse_clean: psycopg.Connection) -> None:
    with pytest.raises(psycopg.errors.UniqueViolation):
        replace_rows(warehouse_clean, HCP_POPULATION, [HCP_ROWS[0], HCP_ROWS[0]], SOURCE_FILE, SHA)


def test_failed_load_keeps_previous_rows(warehouse_clean: psycopg.Connection) -> None:
    replace_rows(warehouse_clean, ONDA_TRAFFIC, ONDA_ROWS, SOURCE_FILE, SHA)
    before = rows(warehouse_clean, ONDA_TRAFFIC)

    with pytest.raises(psycopg.errors.UniqueViolation):
        replace_rows(warehouse_clean, ONDA_TRAFFIC, ONDA_ROWS * 2, SOURCE_FILE, SHA)

    assert rows(warehouse_clean, ONDA_TRAFFIC) == before


def test_load_tourism_end_to_end(warehouse_clean: psycopg.Connection, tmp_path: Path) -> None:
    path = tmp_path / SOURCE_FILE
    wb = openpyxl.Workbook()
    for row in [("provinces", 2019, 2020), ("Marrakech", 8342980, 1791932)]:
        wb.active.append(row)
    wb.save(path)

    load_tourism(warehouse_clean, path, SHA, "tourism-nuitees-destination")
    load_tourism(warehouse_clean, path, SHA, "tourism-nuitees-destination")

    assert rows(warehouse_clean, TOURISM_NUITEES) == [
        ("Marrakech", 2019, 8342980),
        ("Marrakech", 2020, 1791932),
    ]
