import dataclasses

import pytest

from atlas_ma.stats.hcp import PopulationRow
from atlas_ma.stats.load import (
    HCP_POPULATION,
    ONDA_TRAFFIC,
    TOURISM_CAPACITY,
    TOURISM_NUITEES,
    TOURISM_TABLES,
    RawTable,
)
from atlas_ma.stats.onda import AirportTraffic
from atlas_ma.stats.sources import TOURISM
from atlas_ma.stats.tourism import DestinationYear


@pytest.mark.parametrize(
    ("table", "record_type"),
    [
        (HCP_POPULATION, PopulationRow),
        (ONDA_TRAFFIC, AirportTraffic),
        (TOURISM_NUITEES, DestinationYear),
        (TOURISM_CAPACITY, DestinationYear),
    ],
)
def test_table_columns_match_parser_records(table: RawTable, record_type: type) -> None:
    fields = [f.name for f in dataclasses.fields(record_type)]

    assert list(table.columns) == fields
    assert set(table.key) <= set(fields)


def test_every_tourism_source_has_a_table() -> None:
    assert set(TOURISM_TABLES) == {s.source_id for s in TOURISM}


def test_ddl_keys_rows_by_source_file() -> None:
    ddl = ONDA_TRAFFIC.ddl()

    assert "create table if not exists raw.onda_airport_traffic" in ddl
    assert "unique nulls not distinct (source_file, airport_label, year)" in ddl
