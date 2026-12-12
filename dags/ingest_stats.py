"""Fetch the phase 3 statistics files into data/raw/: HCP population, ONDA traffic, tourism.

One task per source family, each updating its own asset. A task that saves no new file is
skipped, so it emits no asset event and nothing downstream reruns for unchanged data.

ONDA cannot be downloaded automatically (bot check, HTTP 403): its December "Dossier
communication" workbooks are saved by hand into data/inbox/onda/ as onda-dossier-YYYY-12.xlsx,
and this DAG registers them.

Orchestration only: sources and file handling live in atlas_ma.stats.sources.
"""

import os
from datetime import date, datetime, timedelta
from pathlib import Path

from airflow.sdk import dag, task
from airflow.sdk.exceptions import AirflowSkipException

from assets import HCP_POPULATION, ONDA_TRAFFIC, TOURISM_STATS


def _data_dir() -> Path:
    return Path(os.environ["ATLAS_DATA_DIR"])


def _run_date(logical_date: datetime | None, dag_run) -> date:
    # Airflow 3 runs without a logical date (e.g. manual triggers) fall back to run_after.
    return (logical_date or dag_run.run_after).date()


def _report(files) -> list[str]:
    """Skip the task (no asset event) unless at least one raw file is new."""
    created = [str(f.path) for f in files if f.created]
    if not created:
        raise AirflowSkipException(f"no new file among {[f.path.name for f in files]}")
    return created


@dag(
    schedule="@monthly",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["ingest", "stats"],
)
def ingest_stats() -> None:
    @task(outlets=[HCP_POPULATION])
    def download_hcp(logical_date: datetime | None = None, dag_run=None) -> list[str]:
        from atlas_ma.stats.sources import HCP_POPULATION as SOURCES
        from atlas_ma.stats.sources import download_sources

        run_date = _run_date(logical_date, dag_run)
        return _report(download_sources(SOURCES, _data_dir() / "raw", run_date))

    @task(outlets=[TOURISM_STATS])
    def download_tourism(logical_date: datetime | None = None, dag_run=None) -> list[str]:
        from atlas_ma.stats.sources import TOURISM, download_sources

        run_date = _run_date(logical_date, dag_run)
        return _report(download_sources(TOURISM, _data_dir() / "raw", run_date))

    @task(outlets=[ONDA_TRAFFIC])
    def register_onda(logical_date: datetime | None = None, dag_run=None) -> list[str]:
        from atlas_ma.stats.sources import ONDA_INBOX, register_onda_inbox

        inbox = _data_dir() / "inbox" / ONDA_INBOX
        run_date = _run_date(logical_date, dag_run)
        return _report(register_onda_inbox(inbox, _data_dir() / "raw", run_date))

    download_hcp()
    download_tourism()
    register_onda()


ingest_stats()
