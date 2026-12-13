"""Build the dbt marts (per-region indicators) after either branch rebuilds its models.

The marts join the OSM and the stats branches, so they are rebuilt whenever one of them
updates (OSM_MODELS or STATS_MODELS). If the other branch has never been built, dbt
fails on the missing relation: run both load DAGs once first. Orchestration only: the
models live in dbt/models/marts.
"""

from datetime import datetime

from airflow.sdk import dag, task

from assets import OSM_MODELS, STATS_MODELS

# dbt runs from its own virtualenv in the image (docker/airflow/Dockerfile).
DBT = "/opt/dbt-venv/bin/dbt"
DBT_PROJECT_DIR = "/opt/atlas_ma/dbt"


@dag(
    schedule=(OSM_MODELS | STATS_MODELS),
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["marts", "dbt"],
)
def build_marts() -> None:
    @task.bash
    def dbt_build() -> str:
        # Only the marts and their tests; the intermediate models are already built by
        # the branch DAGs. Default (eager) test selection: the tests that compare a mart
        # with an intermediate model must run too.
        return (
            f"{DBT} build --project-dir {DBT_PROJECT_DIR} --profiles-dir {DBT_PROJECT_DIR}"
            " --select path:models/marts"
        )

    dbt_build()


build_marts()
