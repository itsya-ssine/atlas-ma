"""Parse ONDA's December "Dossier communication" XLSX: full-year passengers per airport.

The sheet "Trafic aérien par aéroport" has three header rows:
- a group row (PASSAGERS, MOUVEMENTS, FRET (tonnes)), each group spanning several columns;
- a sub-header row (the month, its variation, "CUMUL", its variation);
- a year row, under each sub-header (plain years for the month, dates such as 2025-12-01
  for the cumul).
Then one row per airport and a TOTAL row. In a December edition the cumul columns are
full-year totals: the current year and one or two earlier years (2019 in the 2022 and 2023
editions, as a pre-COVID reference).

Only passengers are kept. Labels are kept verbatim (they change between editions, e.g.
FES-SAISS / FES); the mapping to airports lives in a dbt seed. An empty cell means no
commercial traffic that year (an airport opened or closed) and is kept as None. Each
record carries the edition year so dbt can take every year from the latest edition.
"""

from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import openpyxl

SHEET = "Trafic aérien par aéroport"
_GROUP = "PASSAGERS"
_CUMUL = "CUMUL"
_TOTAL = "TOTAL"


@dataclass(frozen=True)
class AirportTraffic:
    airport_label: str
    year: int
    passengers: int | None
    is_total: bool
    edition_year: int


def _text(cell: object) -> str:
    return "" if cell is None else str(cell).strip()


def _year(cell: object) -> int | None:
    if isinstance(cell, datetime | date):
        return cell.year
    if isinstance(cell, int) and not isinstance(cell, bool):
        return cell
    text = _text(cell)
    return int(text) if len(text) == 4 and text.isdigit() else None


def _count(cell: object, where: str) -> int | None:
    if cell is None or _text(cell) == "":
        return None
    if isinstance(cell, int | float) and not isinstance(cell, bool) and cell >= 0:
        if cell != int(cell):
            raise ValueError(f"{where}: expected a whole number, got {cell!r}")
        return int(cell)
    raise ValueError(f"{where}: expected a non-negative number, got {cell!r}")


def _cumul_columns(rows: list[tuple]) -> tuple[int, dict[int, int]]:
    """Locate the passenger cumul columns; return (year row index, {column: year})."""
    for i, row in enumerate(rows[:-2]):
        cells = [_text(c).upper() for c in row]
        if _GROUP not in cells:
            continue
        start = cells.index(_GROUP)
        end = next((j for j in range(start + 1, len(cells)) if cells[j]), len(cells))
        sub = [_text(c).upper() for c in rows[i + 1][start:end]]
        if _CUMUL not in sub:
            raise ValueError(f"no {_CUMUL} column under {_GROUP}")
        years: dict[int, int] = {}
        for col in range(start + sub.index(_CUMUL), end):
            year = _year(rows[i + 2][col])
            if year is None:
                break
            years[col] = year
        if not years:
            raise ValueError(f"no years under {_CUMUL}")
        return i + 2, years
    raise ValueError(f"header row with {_GROUP} not found")


def parse_airport_traffic(path: Path) -> list[AirportTraffic]:
    """Return full-year passengers per airport and year, plus the TOTAL row per year.

    Raises if the layout is not recognised, if there is no TOTAL row, or if the
    airports do not add up to it.
    """
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        if SHEET not in wb.sheetnames:
            raise ValueError(f"{path.name}: sheet {SHEET!r} not found in {wb.sheetnames}")
        rows = [tuple(r) for r in wb[SHEET].iter_rows(values_only=True)]
    finally:
        wb.close()

    year_row, years = _cumul_columns(rows)
    edition = max(years.values())
    records: list[AirportTraffic] = []
    totals: dict[int, int | None] = {}
    for row in rows[year_row + 1 :]:
        label = _text(row[0]) if row else ""
        if not label:
            continue
        is_total = label.upper() == _TOTAL
        for col, year in years.items():
            cell = row[col] if col < len(row) else None
            passengers = _count(cell, f"{path.name}: {label} {year}")
            records.append(AirportTraffic(label, year, passengers, is_total, edition))
            if is_total:
                totals[year] = passengers
        if is_total:
            break
    else:
        raise ValueError(f"{path.name}: no {_TOTAL} row")

    for year, total in totals.items():
        airports = sum(r.passengers or 0 for r in records if r.year == year and not r.is_total)
        if airports != total:
            raise ValueError(f"{path.name}: {year} airports sum to {airports}, TOTAL is {total}")
    return records
