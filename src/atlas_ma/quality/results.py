"""Record quality check results in the warehouse schema ``quality``, one set per check run.

Two tables, both keyed by ``run_id`` (the Airflow run that did the checks). Recording a run
again replaces its rows, so a retried task never duplicates them.
- ``quality.test_results``: one row per dbt test (data and unit tests), read from the
  ``run_results.json`` that ``dbt test`` writes.
- ``quality.raw_file_checks``: one row per raw file and outcome (``ok`` or an issue kind
  from atlas_ma.quality.raw_integrity).
The rows that make a data test fail are kept by dbt itself (store_failures), in tables of
the same schema named in ``failures_relation``.
"""

import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import psycopg

from atlas_ma.quality.raw_integrity import RawIssue

DDL = """
create schema if not exists quality;

create table if not exists quality.test_results (
    run_id            text             not null,
    invocation_id     text             not null,
    generated_at      timestamptz      not null,
    unique_id         text             not null,
    test_name         text             not null,
    test_kind         text             not null,
    status            text             not null,
    failures          integer,
    message           text,
    execution_time_s  double precision,
    failures_relation text,
    primary key (run_id, unique_id)
);

create table if not exists quality.raw_file_checks (
    run_id      text        not null,
    checked_at  timestamptz not null default now(),
    file        text        not null,
    outcome     text        not null,
    detail      text,
    primary key (run_id, file, outcome)
);
"""

# dbt statuses of a test that did not pass. "warn" is reported, not a failure.
FAILED_STATUSES = frozenset({"fail", "error"})
_TEST_KINDS = {"test": "data", "unit_test": "unit"}


@dataclass(frozen=True)
class DbtTestResult:
    unique_id: str
    test_name: str
    test_kind: str
    status: str
    failures: int | None
    message: str | None
    execution_time_s: float | None
    failures_relation: str | None


@dataclass(frozen=True)
class RunResults:
    invocation_id: str
    generated_at: datetime
    tests: list[DbtTestResult]


def parse_run_results(path: Path) -> RunResults:
    """Read the test results from a dbt ``run_results.json``; models and seeds are skipped."""
    data = json.loads(path.read_text())
    tests = []
    for result in data["results"]:
        resource_type, _project, *name = result["unique_id"].split(".")
        if resource_type not in _TEST_KINDS:
            continue
        # Generic data tests end with a hash suffix; unit tests are model.test_name.
        if resource_type == "test" and len(name) > 1:
            name = name[:-1]
        tests.append(
            DbtTestResult(
                unique_id=result["unique_id"],
                test_name=".".join(name),
                test_kind=_TEST_KINDS[resource_type],
                status=result["status"],
                failures=result.get("failures"),
                message=result.get("message"),
                execution_time_s=result.get("execution_time"),
                failures_relation=result.get("relation_name"),
            )
        )
    meta = data["metadata"]
    return RunResults(
        invocation_id=meta["invocation_id"],
        generated_at=datetime.fromisoformat(meta["generated_at"]),
        tests=tests,
    )


def status_counts(results: RunResults) -> dict[str, int]:
    """Number of tests per dbt status, e.g. {"pass": 120, "warn": 1}."""
    return dict(Counter(test.status for test in results.tests))


def record_test_results(conn: psycopg.Connection, run_id: str, results: RunResults) -> int:
    """Replace the test results of ``run_id`` with ``results``; return the row count."""
    with conn.transaction():
        conn.execute(DDL)
        conn.execute("delete from quality.test_results where run_id = %s", (run_id,))
        with conn.cursor() as cur:
            cur.executemany(
                """
                insert into quality.test_results (
                    run_id, invocation_id, generated_at, unique_id, test_name, test_kind,
                    status, failures, message, execution_time_s, failures_relation
                ) values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                [
                    (
                        run_id,
                        results.invocation_id,
                        results.generated_at,
                        t.unique_id,
                        t.test_name,
                        t.test_kind,
                        t.status,
                        t.failures,
                        t.message,
                        t.execution_time_s,
                        t.failures_relation,
                    )
                    for t in results.tests
                ],
            )
    return len(results.tests)


def record_raw_checks(
    conn: psycopg.Connection, run_id: str, files: list[str], issues: list[RawIssue]
) -> int:
    """Replace the raw file checks of ``run_id``: one row per issue, ``ok`` for the other
    checked files. Return the row count."""
    with_issue = {issue.file for issue in issues}
    rows = [(run_id, issue.file, str(issue.kind), issue.detail) for issue in issues]
    rows += [(run_id, name, "ok", None) for name in files if name not in with_issue]
    with conn.transaction():
        conn.execute(DDL)
        conn.execute("delete from quality.raw_file_checks where run_id = %s", (run_id,))
        with conn.cursor() as cur:
            cur.executemany(
                "insert into quality.raw_file_checks (run_id, file, outcome, detail)"
                " values (%s, %s, %s, %s)",
                rows,
            )
    return len(rows)
