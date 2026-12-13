"""Daily quality checks: raw file integrity and every dbt test, recorded in schema `quality`.

- check_raw_files re-hashes data/raw/ against the checksum sidecars, records one row per
  file, and fails if any file changed or lost its sidecar.
- dbt_test runs all dbt tests (data and unit), writing its artefacts to a folder of its
  own so a branch DAG running dbt at the same time cannot overwrite them.
- record_test_results stores the results, even when tests failed (trigger rule all_done),
  then deletes dbt's artefacts for the run.
- fail_if_tests_failed fails the run when a test failed: without it the run would be
  green, because Airflow judges a run by its last tasks, and recording succeeded.
Orchestration only: the checks live in atlas_ma.quality.
"""

import os
import shutil
from datetime import datetime
from pathlib import Path

from airflow.sdk import dag, get_current_context, task
from airflow.sdk.exceptions import AirflowFailException

# dbt runs from its own virtualenv in the image (docker/airflow/Dockerfile).
DBT = "/opt/dbt-venv/bin/dbt"
DBT_PROJECT_DIR = "/opt/atlas_ma/dbt"


def _target_path(run_id: str) -> Path:
    return Path("/tmp/dbt/quality") / run_id.replace(":", "_").replace("+", "_")


@dag(
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["quality"],
)
def data_quality() -> None:
    @task
    def check_raw_files() -> int:
        from atlas_ma.quality.raw_integrity import raw_dir_files, verify_raw_dir
        from atlas_ma.quality.results import record_raw_checks
        from atlas_ma.warehouse import connect

        raw_dir = Path(os.environ["ATLAS_DATA_DIR"]) / "raw"
        files = [path.name for path in raw_dir_files(raw_dir)]
        issues = verify_raw_dir(raw_dir)
        with connect() as conn:
            record_raw_checks(conn, get_current_context()["run_id"], files, issues)
        if issues:
            lines = "\n".join(f"{i.file}: {i.kind} ({i.detail})" for i in issues)
            raise AirflowFailException(f"{len(issues)} raw file issue(s):\n{lines}")
        return len(files)

    @task.bash
    def dbt_test() -> str:
        target = _target_path(get_current_context()["run_id"])
        return (
            f"{DBT} test --project-dir {DBT_PROJECT_DIR} --profiles-dir {DBT_PROJECT_DIR}"
            f" --target-path {target}"
        )

    @task(trigger_rule="all_done")
    def record_test_results() -> dict[str, int]:
        from atlas_ma.quality import results
        from atlas_ma.warehouse import connect

        run_id = get_current_context()["run_id"]
        target = _target_path(run_id)
        # Missing when dbt stopped before running any test (e.g. a compilation error).
        run_results = results.parse_run_results(target / "run_results.json")
        with connect() as conn:
            results.record_test_results(conn, run_id, run_results)
        # dbt's artefacts (~5 MB) are not needed once recorded. On an error above they
        # are kept, to debug.
        shutil.rmtree(target)
        return results.status_counts(run_results)

    @task
    def fail_if_tests_failed(counts: dict[str, int]) -> None:
        from atlas_ma.quality.results import FAILED_STATUSES

        failed = {status: n for status, n in counts.items() if status in FAILED_STATUSES}
        if failed:
            raise AirflowFailException(f"dbt tests did not pass: {failed} (all: {counts})")

    check_raw_files()
    counts = record_test_results()
    dbt_test() >> counts
    fail_if_tests_failed(counts)


data_quality()
