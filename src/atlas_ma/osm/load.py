"""Load an OSM extract into raw.osm_features and raw.osm_boundaries.

Idempotent: inside one transaction, rows from the same source file are deleted, then the
new rows are inserted. Loading the same file twice gives the same rows.
"""

import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

import psycopg

from atlas_ma.osm.extract import extract

DDL = """
create table if not exists raw.osm_features (
    source_file   text        not null,
    source_sha256 text        not null,
    loaded_at     timestamptz not null default now(),
    osm_type      char(1)     not null check (osm_type in ('n', 'w', 'r')),
    osm_id        bigint      not null,
    category      text        not null,
    name          text,
    tags          jsonb       not null,
    geom          geometry(Geometry, 4326) not null,
    primary key (source_file, osm_type, osm_id)
);
create index if not exists osm_features_geom_idx on raw.osm_features using gist (geom);

create table if not exists raw.osm_boundaries (
    source_file   text        not null,
    source_sha256 text        not null,
    loaded_at     timestamptz not null default now(),
    osm_id        bigint      not null,
    admin_level   text        not null,
    name          text,
    ref           text,
    tags          jsonb       not null,
    geom          geometry(MultiPolygon, 4326) not null,
    primary key (source_file, osm_id)
);
create index if not exists osm_boundaries_geom_idx on raw.osm_boundaries using gist (geom);
"""


@dataclass(frozen=True)
class LoadStats:
    features: int
    boundaries: int
    skipped: dict[str, int]


def _copy_rows(
    conn: psycopg.Connection,
    target: str,
    columns: dict[str, str],
    rows: Iterable[Sequence[object]],
    source_file: str,
    sha256: str,
) -> int:
    """COPY rows (``columns`` in order, then hex WKB) into a temp table, then into ``target``.

    PostGIS can't read SRID-less WKB straight into a 4326 column, hence the temp table:
    the insert decodes the WKB and sets the SRID.
    """
    cols = ", ".join(columns)
    typed = ", ".join(f"{name} {sql_type}" for name, sql_type in columns.items())
    conn.execute(f"create temp table _load ({typed}, geom_hex text)")
    with conn.cursor().copy(f"copy _load ({cols}, geom_hex) from stdin") as copy:
        for row in rows:
            copy.write_row(row)
    cur = conn.execute(
        f"insert into {target} (source_file, source_sha256, {cols}, geom)"
        f" select %s, %s, {cols}, st_setsrid(st_geomfromwkb(decode(geom_hex, 'hex')), 4326)"
        " from _load",
        (source_file, sha256),
    )
    conn.execute("drop table _load")
    return cur.rowcount


def load_osm(conn: psycopg.Connection, pbf: Path, sha256: str) -> LoadStats:
    """Extract ``pbf`` and replace its rows in the raw tables, in one transaction."""
    data = extract(pbf)
    source_file = pbf.name
    with conn.transaction():
        conn.execute(DDL)
        conn.execute("delete from raw.osm_features where source_file = %s", (source_file,))
        conn.execute("delete from raw.osm_boundaries where source_file = %s", (source_file,))
        n_features = _copy_rows(
            conn,
            "raw.osm_features",
            {
                "osm_type": "char(1)",
                "osm_id": "bigint",
                "category": "text",
                "name": "text",
                "tags": "jsonb",
            },
            (
                (f.osm_type, f.osm_id, f.category, f.name, json.dumps(f.tags), f.geom_wkb)
                for f in data.features
            ),
            source_file,
            sha256,
        )
        n_boundaries = _copy_rows(
            conn,
            "raw.osm_boundaries",
            {
                "osm_id": "bigint",
                "admin_level": "text",
                "name": "text",
                "ref": "text",
                "tags": "jsonb",
            },
            (
                (b.osm_id, b.admin_level, b.name, b.ref, json.dumps(b.tags), b.geom_wkb)
                for b in data.boundaries
            ),
            source_file,
            sha256,
        )
    return LoadStats(n_features, n_boundaries, dict(data.skipped))
