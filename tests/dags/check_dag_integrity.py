"""Fail if any DAG in the dags folder cannot be imported, or if there are none.

Runs inside the Airflow container (Airflow is not installed in the local .venv):
    make dag-check
Named check_* rather than test_* so the local pytest run does not collect it.
"""

import sys

from airflow.dag_processing.dagbag import DagBag

DAGS_FOLDER = "/opt/airflow/dags"


def main() -> int:
    bag = DagBag(dag_folder=DAGS_FOLDER)
    for path, error in bag.import_errors.items():
        print(f"IMPORT ERROR in {path}:\n{error}", file=sys.stderr)
    if bag.import_errors:
        return 1
    if not bag.dag_ids:
        print(f"No DAGs found in {DAGS_FOLDER}", file=sys.stderr)
        return 1
    print(f"OK: {len(bag.dag_ids)} DAG(s) loaded: {', '.join(sorted(bag.dag_ids))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
