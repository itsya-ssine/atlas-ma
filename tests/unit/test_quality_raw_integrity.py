from datetime import date
from pathlib import Path

import pytest

from atlas_ma.ingest.download import RawName, parse_raw_filename, raw_filename, register_raw
from atlas_ma.quality.raw_integrity import IssueKind, verify_raw_dir

SHA = "ab" * 32


def stored(raw_dir: Path, tmp_path: Path, body: bytes = b"content") -> Path:
    """Store a valid raw file (with its sidecar) the way the ingest DAGs do."""
    src = tmp_path / "src.xlsx"
    src.write_bytes(body)
    return register_raw(src, raw_dir, "hcp-population", ".xlsx", date(2026, 12, 12)).path


@pytest.fixture
def raw_dir(tmp_path: Path) -> Path:
    path = tmp_path / "raw"
    path.mkdir()
    return path


def kinds(raw_dir: Path) -> list[IssueKind]:
    return [issue.kind for issue in verify_raw_dir(raw_dir)]


def test_parse_raw_filename_inverts_raw_filename() -> None:
    name = raw_filename("geofabrik-morocco", date(2026, 12, 10), SHA, ".osm.pbf")
    assert parse_raw_filename(name) == RawName(
        "geofabrik-morocco", date(2026, 12, 10), SHA[:12], ".osm.pbf"
    )


@pytest.mark.parametrize(
    "name",
    [
        "notes.txt",
        "Bad_2026-12-10_abababababab.xlsx",
        "src_2026-13-40_abababababab.xlsx",
        "src_2026-12-10_abab.xlsx",
        "src_2026-12-10_abababababab",
    ],
)
def test_parse_raw_filename_rejects_other_names(name: str) -> None:
    assert parse_raw_filename(name) is None


def test_clean_dir_has_no_issues(raw_dir: Path, tmp_path: Path) -> None:
    stored(raw_dir, tmp_path, b"one")
    stored(raw_dir, tmp_path, b"two")
    (raw_dir / ".tmp").mkdir(exist_ok=True)
    (raw_dir / ".gitkeep").touch()
    assert verify_raw_dir(raw_dir) == []


def test_modified_content_is_a_digest_mismatch(raw_dir: Path, tmp_path: Path) -> None:
    path = stored(raw_dir, tmp_path)
    path.write_bytes(b"changed")
    assert kinds(raw_dir) == [IssueKind.DIGEST_MISMATCH]


def test_missing_sidecar(raw_dir: Path, tmp_path: Path) -> None:
    path = stored(raw_dir, tmp_path)
    path.with_name(path.name + ".sha256").unlink()
    assert kinds(raw_dir) == [IssueKind.MISSING_SIDECAR]


def test_orphan_sidecar(raw_dir: Path, tmp_path: Path) -> None:
    stored(raw_dir, tmp_path).unlink()
    assert kinds(raw_dir) == [IssueKind.ORPHAN_SIDECAR]


@pytest.mark.parametrize("sidecar_text", ["garbage\n", f"{SHA}  some-other-file.xlsx\n"])
def test_malformed_sidecar(raw_dir: Path, tmp_path: Path, sidecar_text: str) -> None:
    path = stored(raw_dir, tmp_path)
    path.with_name(path.name + ".sha256").write_text(sidecar_text)
    assert kinds(raw_dir) == [IssueKind.BAD_SIDECAR]


def test_renamed_file_is_a_name_mismatch(raw_dir: Path, tmp_path: Path) -> None:
    path = stored(raw_dir, tmp_path)
    sidecar = path.with_name(path.name + ".sha256")
    renamed = raw_dir / f"hcp-population_2026-12-12_{'0' * 12}.xlsx"
    path.rename(renamed)
    digest = sidecar.read_text().split()[0]
    sidecar.unlink()
    renamed.with_name(renamed.name + ".sha256").write_text(f"{digest}  {renamed.name}\n")
    assert kinds(raw_dir) == [IssueKind.NAME_MISMATCH]


def test_file_not_in_raw_format_is_a_bad_name(raw_dir: Path) -> None:
    (raw_dir / "manual-copy.xlsx").write_bytes(b"x")
    assert kinds(raw_dir) == [IssueKind.BAD_NAME]
