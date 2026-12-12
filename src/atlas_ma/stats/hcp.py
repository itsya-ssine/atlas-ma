"""Parse the HCP "Population légale" RGPH 2024 XLSX into national, region, province, commune rows.

The single sheet repeats itself: a national/region summary (total, then urban, then rural), a
region/province summary (same three blocks), then the full tree, province by province, with
cercles, communes, arrondissements and "dont le centre urbain" sub-rows. Adding all rows
counts people several times over. This parser therefore:
- keeps only the national, region, province (province or préfecture) and commune levels;
- tags each row with its milieu (total, urbain, rural) from the label suffix;
- keeps one row per (level, milieu, code), and raises if a repeat carries different figures;
- links each province to its region and each commune to its province through the geographic
  code (a province code is its region code + 3 digits; a commune code starts with its
  province code).
Labels the parser does not recognise raise, so a new layout is never loaded silently.
"""

from dataclasses import dataclass
from pathlib import Path

import openpyxl

_MILIEU_SUFFIXES = {" (milieu urbain)": "urbain", " (milieu rural)": "rural"}
# Label prefixes, most specific first. None marks rows that are dropped on purpose: they
# subdivide a province or a commune whose own row is kept.
_PREFIXES: tuple[tuple[str, str | None], ...] = (
    ("Ensemble du territoire national", "national"),
    ("Région ", "region"),
    ("Préfecture d'arrondissement", None),  # singular and plural
    ("Préfecture ", "province"),
    ("Province ", "province"),
    ("Commune ", "commune"),
    ("Cercle ", None),
    ("Arrondissement ", None),
    ("dont ", None),
)
_EXPECTED_HEADER = ("Marocains", "Étrangers", "Population", "Ménages")


@dataclass(frozen=True)
class PopulationRow:
    level: str
    milieu: str  # total, urbain or rural
    hcp_code: str | None  # None for the national row
    region_code: str | None  # zero-padded, as in the dbt seed `regions`
    province_code: str | None
    label_fr: str
    marocains: int
    etrangers: int
    population: int
    menages: int
    # The "*" communes: figures supplied by the local administration (seasonal mobility).
    local_admin_estimate: bool


def _classify(label: str) -> tuple[str | None, str, str, bool]:
    """Return (level or None to drop, milieu, clean label, local_admin_estimate)."""
    milieu = "total"
    for suffix, name in _MILIEU_SUFFIXES.items():
        if label.endswith(suffix):
            label, milieu = label.removesuffix(suffix), name
    estimate = label.endswith("*")
    label = label.rstrip("*").strip()
    for prefix, level in _PREFIXES:
        if label.startswith(prefix) or label == prefix.strip():
            return level, milieu, label, estimate
    raise ValueError(f"unrecognised HCP label: {label!r}")


def _count(cell: object, label: str) -> int:
    if isinstance(cell, int) and not isinstance(cell, bool) and cell >= 0:
        return cell
    raise ValueError(f"{label}: expected a non-negative integer, got {cell!r}")


def _find_header(rows: list[tuple]) -> int:
    for i, row in enumerate(rows):
        if tuple(row[1:5]) == _EXPECTED_HEADER:
            return i
    raise ValueError(f"header row {_EXPECTED_HEADER} not found")


def _province_of(code: str, provinces: set[str]) -> str:
    matches = [p for p in provinces if code.startswith(p)]
    if len(matches) != 1:
        raise ValueError(f"commune code {code} matches provinces {sorted(matches)}")
    return matches[0]


def parse_population(path: Path) -> list[PopulationRow]:
    """Parse the HCP legal-population workbook; see the module docstring for the rules."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        rows = list(wb.worksheets[0].iter_rows(values_only=True))
    finally:
        wb.close()

    kept: dict[tuple[str, str, str | None], tuple] = {}
    for row in rows[_find_header(rows) + 1 :]:
        label_cell, *_, code_cell = row[:7]
        if label_cell is None or str(label_cell).startswith("*"):
            continue  # blank line or the footnote
        level, milieu, label, estimate = _classify(str(label_cell).strip())
        if level is None:
            continue
        code = None if code_cell is None else str(code_cell).strip()
        if (code is None) != (level == "national"):
            raise ValueError(f"{label}: unexpected geographic code {code_cell!r}")
        figures = tuple(_count(c, label) for c in row[1:5])
        key = (level, milieu, code)
        previous = kept.get(key)
        if previous is not None and previous[2] != figures:
            raise ValueError(f"{label} ({milieu}) appears twice with different figures")
        kept.setdefault(key, (label, estimate, figures))

    regions = {code for (level, _, code) in kept if level == "region" and code}
    provinces = {code for (level, _, code) in kept if level == "province" and code}
    out: list[PopulationRow] = []
    for (level, milieu, code), (label, estimate, figures) in kept.items():
        region = province = None
        if level == "region":
            region = code
        elif level == "province" and code:
            province, region = code, code[:-3]
            if region not in regions:
                raise ValueError(f"{label}: code {code} has no region {region}")
        elif level == "commune" and code:
            province = _province_of(code, provinces)
            region = province[:-3]
        out.append(
            PopulationRow(
                level=level,
                milieu=milieu,
                hcp_code=code,
                region_code=region.zfill(2) if region else None,
                province_code=province,
                label_fr=label,
                marocains=figures[0],
                etrangers=figures[1],
                population=figures[2],
                menages=figures[3],
                local_admin_estimate=estimate,
            )
        )
    return out
