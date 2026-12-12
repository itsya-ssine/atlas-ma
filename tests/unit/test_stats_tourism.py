from pathlib import Path

import openpyxl
import pytest

from atlas_ma.stats.tourism import DestinationYear, parse_by_destination


def _xlsx(path: Path, rows: list[tuple]) -> Path:
    wb = openpyxl.Workbook()
    for row in rows:
        wb.active.append(row)
    wb.save(path)
    return path


def test_wide_years_become_rows(tmp_path: Path) -> None:
    path = _xlsx(
        tmp_path / "t.xlsx",
        [
            ("provinces", 2019, 2020),
            (" Agadir+Taghazout ", 6048411, 1861507),
            (),
            ("Fès", 1117579, 0),
        ],
    )

    assert parse_by_destination(path) == [
        DestinationYear("Agadir+Taghazout", 2019, 6048411),
        DestinationYear("Agadir+Taghazout", 2020, 1861507),
        DestinationYear("Fès", 2019, 1117579),
        DestinationYear("Fès", 2020, 0),
    ]


def test_accepts_years_stored_as_text(tmp_path: Path) -> None:
    path = _xlsx(tmp_path / "t.xlsx", [("provinces", "2019"), ("Rabat", 785490)])

    assert parse_by_destination(path) == [DestinationYear("Rabat", 2019, 785490)]


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ([("provinces", "total"), ("Rabat", 1)], "expected a year"),
        ([("provinces", 2019, 2020), ("Rabat", 1)], "non-negative number"),
        ([("provinces", 2019), ("Rabat", -1)], "non-negative number"),
        ([("provinces", 2019), ("Rabat", 1.5)], "whole number"),
        ([("provinces", 2019), ("Rabat", 1), ("Rabat", 2)], "appears twice"),
        ([("provinces", 2019), (None, 1)], "no destination"),
    ],
)
def test_rejects_unexpected_layout(tmp_path: Path, rows: list[tuple], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        parse_by_destination(_xlsx(tmp_path / "t.xlsx", rows))
