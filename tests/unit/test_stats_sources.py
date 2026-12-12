from datetime import date
from pathlib import Path

import pytest

from atlas_ma.ingest.download import raw_filename
from atlas_ma.stats.sources import (
    HCP_POPULATION,
    TOURISM,
    onda_raw_source_ids,
    onda_source_id,
    register_onda_inbox,
)

SHA = "0" * 64


def test_remote_source_ids_are_unique_and_valid() -> None:
    sources = HCP_POPULATION + TOURISM
    ids = [s.source_id for s in sources]

    assert len(ids) == len(set(ids))
    for s in sources:
        raw_filename(s.source_id, date(2026, 12, 12), SHA, s.suffix)
        assert s.url.startswith("https://")


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("onda-dossier-2025-12.xlsx", "onda-dossier-2025-12"),
        ("onda-dossier-2023-12.xlsx", "onda-dossier-2023-12"),
        ("onda-dossier-2025-11.xlsx", None),
        ("onda-dossier-25-12.xlsx", None),
        ("ONDA-dossier-2025-12.xlsx", None),
        ("onda-dossier-2025-12.XLSX", None),
        ("onda-traffic-2024.pdf", None),
        ("Dossier+communication+Décembre+2025.xlsx", None),
    ],
)
def test_onda_source_id(name: str, expected: str | None) -> None:
    assert onda_source_id(name) == expected


def test_register_onda_inbox(tmp_path: Path) -> None:
    inbox, raw = tmp_path / "inbox", tmp_path / "raw"
    inbox.mkdir()
    (inbox / ".gitkeep").touch()
    (inbox / "onda-dossier-2023-12.xlsx").write_bytes(b"2023")
    (inbox / "onda-dossier-2025-12.xlsx").write_bytes(b"2025")

    first = register_onda_inbox(inbox, raw, date(2026, 12, 12))
    again = register_onda_inbox(inbox, raw, date(2026, 12, 13))

    assert [f.path.name.split("_")[0] for f in first] == [
        "onda-dossier-2023-12",
        "onda-dossier-2025-12",
    ]
    assert all(f.created for f in first)
    assert not any(f.created for f in again)


def test_register_onda_inbox_rejects_misnamed_files(tmp_path: Path) -> None:
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    (inbox / "onda-dossier-2025-12.xlsx").write_bytes(b"2025")
    (inbox / "Dossier communication Novembre 2025.xlsx").write_bytes(b"x")

    with pytest.raises(ValueError, match=r"Novembre 2025\.xlsx"):
        register_onda_inbox(inbox, tmp_path / "raw", date(2026, 12, 12))

    assert not (tmp_path / "raw").exists()


def test_onda_raw_source_ids(tmp_path: Path) -> None:
    for name in (
        "onda-dossier-2025-12_2026-12-12_798487df0b46.xlsx",
        "onda-dossier-2025-12_2026-12-12_798487df0b46.xlsx.sha256",
        "onda-dossier-2023-12_2026-12-01_2507973ae958.xlsx",
        "onda-dossier-2023-12_2026-12-12_aaaaaaaaaaaa.xlsx",
        "tourism-nuitees-destination_2026-12-12_d2d8df398b23.xlsx",
    ):
        (tmp_path / name).touch()

    assert onda_raw_source_ids(tmp_path) == ["onda-dossier-2023-12", "onda-dossier-2025-12"]
