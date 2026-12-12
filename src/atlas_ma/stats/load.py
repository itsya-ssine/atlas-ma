"""Load parsed statistics files into the warehouse `raw` schema.

Idempotent: inside one transaction, the rows of the same source file are deleted, then
the new rows are COPYed. Loading a file twice gives the same rows; several files (e.g. two
ONDA editions, or a newer HCP download) coexist, told apart by source_file, and dbt staging
picks which one to use.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import psycopg

from atlas_ma.stats.hcp import parse_population
from atlas_ma.stats.onda import parse_airport_traffic
from atlas_ma.stats.tourism import parse_by_destination


@dataclass(frozen=True)
class RawTable:
    name: str
    columns: dict[str, str]  # column name -> SQL type, in record attribute order
    key: tuple[str, ...]  # unique within one source file

    def ddl(self) -> str:
        cols = ",\n    ".join(f"{name} {sql_type}" for name, sql_type in self.columns.items())
        # nulls not distinct: the HCP national row has no code but is still unique.
        return f"""
create table if not exists {self.name} (
    source_file   text        not null,
    source_sha256 text        not null,
    loaded_at     timestamptz not null default now(),
    {cols},
    unique nulls not distinct (source_file, {", ".join(self.key)})
)"""


HCP_POPULATION = RawTable(
    "raw.hcp_population_legale",
    {
        "level": "text not null",
        "milieu": "text not null",
        "hcp_code": "text",
        "region_code": "text",
        "province_code": "text",
        "label_fr": "text not null",
        "marocains": "integer not null",
        "etrangers": "integer not null",
        "population": "integer not null",
        "menages": "integer not null",
        "local_admin_estimate": "boolean not null",
    },
    key=("level", "milieu", "hcp_code"),
)
ONDA_TRAFFIC = RawTable(
    "raw.onda_airport_traffic",
    {
        "airport_label": "text not null",
        "year": "integer not null",
        "passengers": "bigint",
        "is_total": "boolean not null",
        "edition_year": "integer not null",
    },
    key=("airport_label", "year"),
)
_DESTINATION_COLUMNS = {
    "destination_label": "text not null",
    "year": "integer not null",
    "value": "bigint not null",
}
TOURISM_NUITEES = RawTable(
    "raw.tourism_nuitees_destination", _DESTINATION_COLUMNS, ("destination_label", "year")
)
TOURISM_CAPACITY = RawTable(
    "raw.tourism_capacity_destination", _DESTINATION_COLUMNS, ("destination_label", "year")
)
# Tourism source id (atlas_ma.stats.sources) -> its raw table.
TOURISM_TABLES = {
    "tourism-nuitees-destination": TOURISM_NUITEES,
    "tourism-capacity-destination": TOURISM_CAPACITY,
}


def replace_rows(
    conn: psycopg.Connection,
    table: RawTable,
    records: Iterable[object],
    source_file: str,
    sha256: str,
) -> int:
    """Replace the rows of ``source_file`` in ``table`` with ``records``, in one transaction.

    Each record must have one attribute per column of ``table``. Returns the row count.
    """
    cols = ", ".join(["source_file", "source_sha256", *table.columns])
    n = 0
    with conn.transaction():
        conn.execute(table.ddl())
        conn.execute(f"delete from {table.name} where source_file = %s", (source_file,))
        with conn.cursor().copy(f"copy {table.name} ({cols}) from stdin") as copy:
            for record in records:
                copy.write_row([source_file, sha256, *(getattr(record, c) for c in table.columns)])
                n += 1
    return n


def load_hcp_population(conn: psycopg.Connection, path: Path, sha256: str) -> int:
    return replace_rows(conn, HCP_POPULATION, parse_population(path), path.name, sha256)


def load_onda_traffic(conn: psycopg.Connection, path: Path, sha256: str) -> int:
    return replace_rows(conn, ONDA_TRAFFIC, parse_airport_traffic(path), path.name, sha256)


def load_tourism(conn: psycopg.Connection, path: Path, sha256: str, source_id: str) -> int:
    table = TOURISM_TABLES[source_id]
    return replace_rows(conn, table, parse_by_destination(path), path.name, sha256)
