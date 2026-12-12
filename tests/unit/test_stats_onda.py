from datetime import datetime
from pathlib import Path

import openpyxl
import pytest

from atlas_ma.stats.onda import SHEET, AirportTraffic, parse_airport_traffic

# Trimmed copies of the real layouts: a 2023 edition (cumul 2023, 2022, 2019, recovery-rate
# column) and a 2025 edition (cumul 2025, 2024, variation column, no "AEROPORTS" label).
EDITION_2023 = [
    ("Trafic aérien par aéroport",),
    (),
    ("AEROPORTS", "PASSAGERS", None, None, None, None, None, None, None, "MOUVEMENTS"),
    (None, "Décembre", None, None, "Taux Récupération 23-19", "CUMUL ", None, None, "Taux"),
    (
        None,
        "2023",
        "2022",
        "2019",
        None,
        datetime(2023, 12, 1),
        datetime(2022, 12, 1),
        datetime(2019, 12, 1),
        None,
        "2023",
    ),
    ("MOHAMMED V", 816954, 792662, 855316, 0.95, 9790914, 7639986, 10313365, 0.94, 6750),
    ("FES-SAISS", 10, 10, 10, 1.0, 1000, 900, 800, 1.2, 5),
    ("BOUARFA", None, 1, None, None, None, 300, None, None, 1),
    ("TOTAL ", 816964, 792673, 855326, 0.95, 9791914, 7641186, 10314165, 0.94, 6756),
    (),
    ("Source : ONDA",),
]
EDITION_2025 = [
    (None, "PASSAGERS", None, None, None, None, None, "MOUVEMENTS"),
    (None, "Décembre", None, "Var 25-24", "CUMUL ", None, "Var Cumul 25-24", "Décembre"),
    (None, 2025, 2024, None, datetime(2025, 12, 1), datetime(2024, 12, 1), None, 2025),
    ("FES", 151987, 148514, 0.02, 1922102, 1948135, -0.01, 1034),
    ("Es-smara", 927, None, None, 1444, "", None, 18),
    ("TOTAL", 152914, 148514, 0.02, 1923546, 1948135, -0.01, 1052),
]


def _xlsx(path: Path, rows: list[tuple], sheet: str = SHEET) -> Path:
    wb = openpyxl.Workbook()
    wb.active.title = sheet
    for row in rows:
        wb.active.append(row)
    wb.save(path)
    return path


def test_2023_edition_keeps_cumul_passengers_per_year(tmp_path: Path) -> None:
    records = parse_airport_traffic(_xlsx(tmp_path / "o.xlsx", EDITION_2023))

    assert {(r.airport_label, r.year): r.passengers for r in records} == {
        ("MOHAMMED V", 2023): 9790914,
        ("MOHAMMED V", 2022): 7639986,
        ("MOHAMMED V", 2019): 10313365,
        ("FES-SAISS", 2023): 1000,
        ("FES-SAISS", 2022): 900,
        ("FES-SAISS", 2019): 800,
        ("BOUARFA", 2023): None,
        ("BOUARFA", 2022): 300,
        ("BOUARFA", 2019): None,
        ("TOTAL", 2023): 9791914,
        ("TOTAL", 2022): 7641186,
        ("TOTAL", 2019): 10314165,
    }
    assert {r.edition_year for r in records} == {2023}
    assert {r.airport_label for r in records if r.is_total} == {"TOTAL"}


def test_2025_edition_with_empty_text_cell(tmp_path: Path) -> None:
    records = parse_airport_traffic(_xlsx(tmp_path / "o.xlsx", EDITION_2025))

    assert records == [
        AirportTraffic("FES", 2025, 1922102, False, 2025),
        AirportTraffic("FES", 2024, 1948135, False, 2025),
        AirportTraffic("Es-smara", 2025, 1444, False, 2025),
        AirportTraffic("Es-smara", 2024, None, False, 2025),
        AirportTraffic("TOTAL", 2025, 1923546, True, 2025),
        AirportTraffic("TOTAL", 2024, 1948135, True, 2025),
    ]


def test_rejects_airports_not_matching_total(tmp_path: Path) -> None:
    rows = [*EDITION_2025[:-1], ("TOTAL", 0, 0, 0, 1923547, 1948135, 0, 0)]

    with pytest.raises(ValueError, match="2025 airports sum to 1923546, TOTAL is 1923547"):
        parse_airport_traffic(_xlsx(tmp_path / "o.xlsx", rows))


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        (EDITION_2025[:-1], "no TOTAL row"),
        (EDITION_2025[1:], "header row with PASSAGERS not found"),
        (
            [EDITION_2025[0], (None, "Décembre"), *EDITION_2025[2:]],
            "no CUMUL column",
        ),
        (
            [*EDITION_2025[:3], ("FES", 1, 1, 0, -5, 1, 0, 1), EDITION_2025[-1]],
            "non-negative",
        ),
    ],
)
def test_rejects_unexpected_layout(tmp_path: Path, rows: list[tuple], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        parse_airport_traffic(_xlsx(tmp_path / "o.xlsx", rows))


def test_rejects_missing_sheet(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not found"):
        parse_airport_traffic(_xlsx(tmp_path / "o.xlsx", EDITION_2025, sheet="Feuil1"))
