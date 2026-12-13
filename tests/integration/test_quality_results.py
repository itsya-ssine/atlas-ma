from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest

from atlas_ma.quality.raw_integrity import IssueKind, RawIssue
from atlas_ma.quality.results import parse_run_results, record_raw_checks, record_test_results

pytestmark = pytest.mark.integration

FIXTURE = Path(__file__).parents[1] / "fixtures" / "dbt" / "run_results.json"
RUN_ID = "pytest__quality_results"


@pytest.fixture
def warehouse_clean(warehouse: psycopg.Connection) -> Iterator[psycopg.Connection]:
    """Yield the warehouse, then remove this test's rows so the dev warehouse stays clean."""
    try:
        yield warehouse
    finally:
        warehouse.rollback()
        for table in ("quality.test_results", "quality.raw_file_checks"):
            warehouse.execute(f"delete from {table} where run_id = %s", (RUN_ID,))
        warehouse.commit()


def count(conn: psycopg.Connection, table: str) -> int:
    row = conn.execute(f"select count(*) from {table} where run_id = %s", (RUN_ID,)).fetchone()
    assert row is not None
    return row[0]


def test_record_test_results_replaces_the_run(warehouse_clean: psycopg.Connection) -> None:
    results = parse_run_results(FIXTURE)
    assert record_test_results(warehouse_clean, RUN_ID, results) == 4
    assert record_test_results(warehouse_clean, RUN_ID, results) == 4
    assert count(warehouse_clean, "quality.test_results") == 4
    row = warehouse_clean.execute(
        "select status, failures from quality.test_results"
        " where run_id = %s and test_name = 'assert_coverage_osm_counts_match_indicators'",
        (RUN_ID,),
    ).fetchone()
    assert row == ("fail", 3)


def test_record_raw_checks_replaces_the_run(warehouse_clean: psycopg.Connection) -> None:
    files = ["a_2026-01-01_000000000000.xlsx", "a_2026-01-01_000000000000.xlsx.sha256"]
    issues = [RawIssue(files[0], IssueKind.DIGEST_MISMATCH, "content changed")]
    assert record_raw_checks(warehouse_clean, RUN_ID, files, issues) == 2
    assert record_raw_checks(warehouse_clean, RUN_ID, files, issues) == 2
    rows = warehouse_clean.execute(
        "select file, outcome from quality.raw_file_checks where run_id = %s order by file",
        (RUN_ID,),
    ).fetchall()
    assert rows == [(files[0], "digest_mismatch"), (files[1], "ok")]
