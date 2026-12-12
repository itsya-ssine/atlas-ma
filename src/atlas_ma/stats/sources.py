"""Where the phase 3 statistics files come from (see docs/data_sources.md, ADR 0004).

HCP and data.gov.ma serve their files directly, so they are downloaded. ONDA's site
answers automated clients with a bot check (HTTP 403), so its monthly "Dossier
communication" workbooks are downloaded by hand into the inbox and registered from there.
Only the December editions are kept: their year-to-date columns are full-year totals,
for the current year and one or two earlier years.
"""

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from atlas_ma.ingest.download import RawFile, download_raw, register_raw


@dataclass(frozen=True)
class RemoteSource:
    source_id: str
    url: str
    suffix: str


HCP_POPULATION = (
    RemoteSource(
        "hcp-rgph2024-population",
        # "Population légale du Royaume du Maroc selon les résultats du RGPH 2024, format EXCEL"
        "https://www.hcp.ma/file/242341/",
        ".xlsx",
    ),
)

_DATA_GOV_MA = "https://data.gov.ma/data/fr/dataset"
TOURISM = (
    RemoteSource(
        "tourism-nuitees-destination",
        f"{_DATA_GOV_MA}/d9ed90a8-96d3-44fe-b2e0-b78fe92344b5/resource/"
        "82b24c1a-df0c-49b2-9ce9-34e03833e3f9/download/"
        "evolution-nuitees-realisees-etablissements-hebergement-touristique-par-destination.xlsx",
        ".xlsx",
    ),
    RemoteSource(
        "tourism-capacity-destination",
        f"{_DATA_GOV_MA}/7e936358-4257-4caa-bf0d-e93964b552b3/resource/"
        "3bdf7ec3-61de-41e1-877b-d23f658054c5/download/"
        "evolution-par-destination-de-la-capacite-hoteliere-classee-en-lits.xlsx",
        ".xlsx",
    ),
)

ONDA_INBOX = "onda"
ONDA_SUFFIX = ".xlsx"
_ONDA_NAME_RE = re.compile(r"^onda-dossier-(\d{4})-12\.xlsx$")
_ONDA_RAW_RE = re.compile(r"^(onda-dossier-\d{4}-12)_\d{4}-\d{2}-\d{2}_[0-9a-f]+\.xlsx$")


def onda_source_id(inbox_name: str) -> str | None:
    """Map an inbox file name such as ``onda-dossier-2025-12.xlsx`` to its source id.

    Returns None for any other name (including other months), so stray files are never
    ingested.
    """
    m = _ONDA_NAME_RE.match(inbox_name)
    return f"onda-dossier-{m[1]}-12" if m else None


def onda_raw_source_ids(raw_dir: Path) -> list[str]:
    """Source ids of the ONDA editions present in ``raw_dir``, oldest edition first."""
    names = (p.name for p in raw_dir.glob("onda-dossier-*.xlsx"))
    return sorted({m[1] for name in names if (m := _ONDA_RAW_RE.match(name))})


def download_sources(
    sources: tuple[RemoteSource, ...], raw_dir: Path, retrieved: date
) -> list[RawFile]:
    """Download every source into ``raw_dir`` (existing identical files are reused)."""
    return [download_raw(s.url, raw_dir, s.source_id, s.suffix, retrieved) for s in sources]


def register_onda_inbox(inbox_dir: Path, raw_dir: Path, retrieved: date) -> list[RawFile]:
    """Register every correctly named workbook of the ONDA inbox as a raw file.

    Raises if the inbox holds a file with another name: a typo would otherwise be
    ignored silently and that year would be missing.
    """
    files = sorted(p for p in inbox_dir.iterdir() if p.is_file() and not p.name.startswith("."))
    source_ids = {p: onda_source_id(p.name) for p in files}
    unexpected = [p.name for p, source_id in source_ids.items() if source_id is None]
    if unexpected:
        raise ValueError(
            f"unexpected files in {inbox_dir} (expected onda-dossier-YYYY-12.xlsx): {unexpected}"
        )
    return [
        register_raw(p, raw_dir, source_id, ONDA_SUFFIX, retrieved)
        for p, source_id in source_ids.items()
        if source_id is not None
    ]
