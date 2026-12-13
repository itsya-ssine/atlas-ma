from datetime import UTC, datetime
from pathlib import Path

from atlas_ma.quality.results import parse_run_results, status_counts

FIXTURE = Path(__file__).parents[1] / "fixtures" / "dbt" / "run_results.json"


def test_parse_keeps_tests_only() -> None:
    results = parse_run_results(FIXTURE)
    assert results.invocation_id == "4510216d-f0a5-4b07-ae82-76131da4ffb0"
    assert results.generated_at == datetime(2026, 12, 13, 22, 32, 11, 359354, tzinfo=UTC)
    assert [t.unique_id.split(".")[0] for t in results.tests] == [
        "test",
        "test",
        "test",
        "unit_test",
    ]


def test_parse_names_and_kinds() -> None:
    tests = {t.test_name: t for t in parse_run_results(FIXTURE).tests}
    assert set(tests) == {
        "row_count_mart_osm_coverage_24",  # generic test: hash suffix dropped
        "assert_coverage_osm_counts_match_indicators",  # singular test
        "assert_indicator_drift_within_bounds",
        "mart_osm_coverage.test_mart_osm_coverage_ratio",  # unit test: model.test
    }
    assert tests["mart_osm_coverage.test_mart_osm_coverage_ratio"].test_kind == "unit"
    assert tests["row_count_mart_osm_coverage_24"].test_kind == "data"


def test_parse_failure_details() -> None:
    tests = {t.test_name: t for t in parse_run_results(FIXTURE).tests}
    failed = tests["assert_coverage_osm_counts_match_indicators"]
    assert failed.status == "fail"
    assert failed.failures == 3
    assert failed.message == "Got 3 results, configured to fail if != 0"
    assert failed.failures_relation == (
        '"atlas"."quality"."assert_coverage_osm_counts_match_indicators"'
    )
    assert tests["mart_osm_coverage.test_mart_osm_coverage_ratio"].failures_relation is None


def test_status_counts() -> None:
    assert status_counts(parse_run_results(FIXTURE)) == {"pass": 2, "fail": 1, "warn": 1}
