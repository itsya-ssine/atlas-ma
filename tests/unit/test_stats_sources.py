from datetime import date
from pathlib import Path

import pytest

from atlas_ma.ingest.download import raw_filename
from atlas_ma.stats.sources import (
    HCP_POPULATION,
    TOURISM,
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
        ("onda-traffic-2024.pdf", "onda-traffic-2024"),
        ("onda-traffic-2019.pdf", "onda-traffic-2019"),
        ("onda-traffic-24.pdf", None),
        ("ONDA-traffic-2024.pdf", None),
        ("onda-traffic-2024.PDF", None),
        ("CP Trafic aérien 2025 FR.pdf", None),
    ],
)
def test_onda_source_id(name: str, expected: str | None) -> None:
    assert onda_source_id(name) == expected


def test_register_onda_inbox(tmp_path: Path) -> None:
    inbox, raw = tmp_path / "inbox", tmp_path / "raw"
    inbox.mkdir()
    (inbox / ".gitkeep").touch()
    (inbox / "onda-traffic-2019.pdf").write_bytes(b"2019")
    (inbox / "onda-traffic-2024.pdf").write_bytes(b"2024")

    first = register_onda_inbox(inbox, raw, date(2026, 12, 12))
    again = register_onda_inbox(inbox, raw, date(2026, 12, 13))

    assert [f.path.name.split("_")[0] for f in first] == ["onda-traffic-2019", "onda-traffic-2024"]
    assert all(f.created for f in first)
    assert not any(f.created for f in again)


def test_register_onda_inbox_rejects_misnamed_files(tmp_path: Path) -> None:
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    (inbox / "onda-traffic-2024.pdf").write_bytes(b"2024")
    (inbox / "CP Trafic 2025.pdf").write_bytes(b"x")

    with pytest.raises(ValueError, match=r"CP Trafic 2025\.pdf"):
        register_onda_inbox(inbox, tmp_path / "raw", date(2026, 12, 12))

    assert not (tmp_path / "raw").exists()
