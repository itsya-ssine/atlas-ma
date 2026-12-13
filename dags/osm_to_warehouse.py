"""Load the newest OSM extract into PostGIS, then build the OSM dbt models.

Runs whenever ingest_geofabrik_morocco updates the GEOFABRIK_MOROCCO_OSM asset.
Orchestration only: extraction and loading live in atlas_ma.osm, the models in dbt/.
"""

import os
from datetime import datetime
from pathlib import Path

from airflow.sdk import dag, task

from assets import GEOFABRIK_MOROCCO_OSM, OSM_MODELS

# dbt runs from its own virtualenv in the image (docker/airflow/Dockerfile), so its
# dependencies never mix with Airflow's.
DBT = "/opt/dbt-venv/bin/dbt"
DBT_PROJECT_DIR = "/opt/atlas_ma/dbt"


@dag(
    schedule=[GEOFABRIK_MOROCCO_OSM],
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["osm", "warehouse", "dbt"],
)
def osm_to_warehouse() -> None:
    @task
    def load_osm() -> dict[str, object]:
        from atlas_ma.ingest.download import latest_raw
        from atlas_ma.osm.load import load_osm as load
        from atlas_ma.warehouse import connect

        raw = latest_raw(
            Path(os.environ["ATLAS_DATA_DIR"]) / "raw", "geofabrik-morocco", ".osm.pbf"
        )
        with connect() as conn:
            stats = load(conn, raw.path, raw.sha256)
        return {
            "source_file": raw.path.name,
            "features": stats.features,
            "boundaries": stats.boundaries,
            "skipped": stats.skipped,
        }

    @task.bash(outlets=[OSM_MODELS])
    def dbt_build() -> str:
        # The models built from OSM (int_settlement_hospital_access is downstream of all of
        # them), everything upstream, and their tests.
        return (
            f"{DBT} build --project-dir {DBT_PROJECT_DIR} --profiles-dir {DBT_PROJECT_DIR}"
            " --select +int_settlement_hospital_access"
            # cautious: only tests whose every input is selected. Both branches share the
            # regions seed, so the default would also run the other branch's tests, which
            # fail when that branch has not been built yet.
            " --indirect-selection cautious"
        )

    load_osm() >> dbt_build()


osm_to_warehouse()
