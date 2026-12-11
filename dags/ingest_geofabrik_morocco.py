"""Download the Geofabrik OpenStreetMap extract for Morocco into data/raw/.

A run that saves a new file updates the GEOFABRIK_MOROCCO_OSM asset, which triggers
osm_to_warehouse. If the content is already on disk, the task is skipped: a skipped task
emits no asset event, so nothing downstream reruns for unchanged data.

Orchestration only: the download, checksum and no-overwrite logic live in
atlas_ma.ingest.download.
"""

import os
from datetime import datetime, timedelta
from pathlib import Path

from airflow.sdk import dag, task
from airflow.sdk.exceptions import AirflowSkipException

from assets import GEOFABRIK_MOROCCO_OSM

GEOFABRIK_MOROCCO_URL = "https://download.geofabrik.de/africa/morocco-latest.osm.pbf"


@dag(
    schedule="@monthly",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    # One download at a time: parallel runs (unpause catch-up, retries, manual triggers)
    # would fetch the same ~245 MB file several times.
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["ingest", "osm"],
)
def ingest_geofabrik_morocco() -> None:
    @task(outlets=[GEOFABRIK_MOROCCO_OSM])
    def download(logical_date: datetime | None = None, dag_run=None) -> dict[str, object]:
        from atlas_ma.ingest.download import download_raw

        # Airflow 3 runs without a logical date (e.g. asset-triggered) fall back to run_after.
        run_date = (logical_date or dag_run.run_after).date()
        raw = download_raw(
            url=GEOFABRIK_MOROCCO_URL,
            dest_dir=Path(os.environ["ATLAS_DATA_DIR"]) / "raw",
            source="geofabrik-morocco",
            suffix=".osm.pbf",
            retrieved=run_date,
        )
        if not raw.created:
            raise AirflowSkipException(f"unchanged since {raw.path.name}: nothing new to load")
        return {
            "path": str(raw.path),
            "sha256": raw.sha256,
            "size": raw.size,
        }

    download()


ingest_geofabrik_morocco()
