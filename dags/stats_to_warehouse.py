"""Load the newest HCP, ONDA and tourism raw files into PostGIS.

Runs whenever ingest_stats updates any of the three stats assets. Every load replaces
the rows of its own source file, so reloading the unchanged families is harmless. A
family with no raw file yet (e.g. no ONDA workbook registered) is skipped.
Orchestration only: parsing and loading live in atlas_ma.stats.
"""

import os
from datetime import datetime
from pathlib import Path

from airflow.sdk import dag, task
from airflow.sdk.exceptions import AirflowSkipException

from assets import HCP_POPULATION, ONDA_TRAFFIC, TOURISM_STATS


def _raw_dir() -> Path:
    return Path(os.environ["ATLAS_DATA_DIR"]) / "raw"


@dag(
    schedule=(HCP_POPULATION | ONDA_TRAFFIC | TOURISM_STATS),
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["stats", "warehouse"],
)
def stats_to_warehouse() -> None:
    @task
    def load_hcp() -> dict[str, int]:
        from atlas_ma.ingest.download import latest_raw
        from atlas_ma.stats.load import load_hcp_population
        from atlas_ma.stats.sources import HCP_POPULATION as SOURCES
        from atlas_ma.warehouse import connect

        loaded = {}
        with connect() as conn:
            for source in SOURCES:
                try:
                    raw = latest_raw(_raw_dir(), source.source_id, source.suffix)
                except FileNotFoundError as exc:
                    raise AirflowSkipException(str(exc)) from exc
                loaded[raw.path.name] = load_hcp_population(conn, raw.path, raw.sha256)
        return loaded

    @task
    def load_onda() -> dict[str, int]:
        from atlas_ma.ingest.download import latest_raw
        from atlas_ma.stats.load import load_onda_traffic
        from atlas_ma.stats.sources import ONDA_SUFFIX, onda_raw_source_ids
        from atlas_ma.warehouse import connect

        source_ids = onda_raw_source_ids(_raw_dir())
        if not source_ids:
            raise AirflowSkipException(f"no ONDA workbook in {_raw_dir()}")
        loaded = {}
        with connect() as conn:
            for source_id in source_ids:
                raw = latest_raw(_raw_dir(), source_id, ONDA_SUFFIX)
                loaded[raw.path.name] = load_onda_traffic(conn, raw.path, raw.sha256)
        return loaded

    @task
    def load_tourism() -> dict[str, int]:
        from atlas_ma.ingest.download import latest_raw
        from atlas_ma.stats.load import load_tourism as load
        from atlas_ma.stats.sources import TOURISM
        from atlas_ma.warehouse import connect

        loaded = {}
        with connect() as conn:
            for source in TOURISM:
                try:
                    raw = latest_raw(_raw_dir(), source.source_id, source.suffix)
                except FileNotFoundError as exc:
                    raise AirflowSkipException(str(exc)) from exc
                loaded[raw.path.name] = load(conn, raw.path, raw.sha256, source.source_id)
        return loaded

    load_hcp()
    load_onda()
    load_tourism()


stats_to_warehouse()
