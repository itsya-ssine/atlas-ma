"""Parse the Ministry of Tourism XLSX files from data.gov.ma (destination and year values).

Both files (overnight stays, classified-hotel bed capacity) share one layout: a single sheet
whose first row is a label cell followed by year columns, then one row per destination.
Destination labels are kept verbatim: the two files spell some of them differently, and the
mapping to provinces lives in a dbt seed.
"""

from dataclasses import dataclass
from pathlib import Path

import openpyxl


@dataclass(frozen=True)
class DestinationYear:
    destination_label: str
    year: int
    value: int


def _year(cell: object) -> int:
    if isinstance(cell, int) and 2000 <= cell <= 2100:
        return cell
    if isinstance(cell, str) and cell.strip().isdigit():
        return _year(int(cell.strip()))
    raise ValueError(f"expected a year in the header row, got {cell!r}")


def _value(cell: object, label: str, year: int) -> int:
    if isinstance(cell, int | float) and not isinstance(cell, bool) and cell >= 0:
        if cell != int(cell):
            raise ValueError(f"{label} {year}: expected a whole number, got {cell!r}")
        return int(cell)
    raise ValueError(f"{label} {year}: expected a non-negative number, got {cell!r}")


def parse_by_destination(path: Path) -> list[DestinationYear]:
    """Turn the wide sheet (destinations in rows, years in columns) into one record per cell.

    Raises on an unexpected layout (non-year header, missing or negative value,
    repeated destination) rather than loading partial data.
    """
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        rows = list(wb.worksheets[0].iter_rows(values_only=True))
    finally:
        wb.close()
    if not rows:
        raise ValueError(f"{path.name}: empty sheet")

    years = [_year(c) for c in rows[0][1:] if c is not None]
    records: list[DestinationYear] = []
    seen: set[str] = set()
    for row in rows[1:]:
        if all(c is None for c in row):
            continue
        label = str(row[0]).strip() if row[0] is not None else ""
        if not label:
            raise ValueError(f"{path.name}: row with values but no destination: {row!r}")
        if label in seen:
            raise ValueError(f"{path.name}: destination {label!r} appears twice")
        seen.add(label)
        cells = list(row[1 : 1 + len(years)])
        cells += [None] * (len(years) - len(cells))
        records.extend(
            DestinationYear(label, year, _value(cell, label, year))
            for year, cell in zip(years, cells, strict=True)
        )
    return records
