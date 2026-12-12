# ADR 0004: Statistics sources and time window

- Status: accepted
- Date: 2026-12-12

## Context
Phase 4 needs per-region denominators (population) and tourism signals (airport traffic,
overnight stays, hotel beds) to put next to the OSM facility counts. The official sources
differ in format, granularity and years covered, and 2020–2021 are distorted by COVID.

## Decision

### Population: HCP RGPH 2024
The legal population of the 2024 census (Excel) is the only denominator. It has region,
province and commune rows with geographic codes, so regions are joined on codes, never
names. The sheet repeats blocks (totals, then urban, then rural, then the full tree with
cercles and arrondissements); the parser keeps one row per level, milieu and code and
raises if a repeat disagrees. dbt tests check that every level adds up to the published
36,828,330.

### Air traffic: ONDA December "Dossier communication" workbooks
ONDA publishes no yearly per-airport file, but each monthly workbook has a year-to-date
column per airport, so the December edition gives full years. The 2023-12 edition covers
2023, 2022 and 2019; the 2025-12 edition covers 2025 and 2024. ONDA revises earlier
figures, so each year is taken from the newest edition that contains it, as a whole (an
airport missing from the newest edition is not filled in from an older one). ONDA's site
blocks automated downloads, so the workbooks are saved by hand into `data/inbox/onda/`
and registered into `data/raw/` by the ingest DAG. Yearly PDF press releases were the
first plan; they turned out not to hold per-airport tables.

### Tourism: Ministry of Tourism open data, 2012–2020
The only machine-readable regional series found is on data.gov.ma (ODbL): overnight
stays and classified hotel beds per tourist destination, 2012–2020. Destinations are
tourist areas, not administrative units (Oujda-Saidia spans two provinces), so a seed
maps each one to its region. That mapping also covers 2012–2014 without a crosswalk from
the 16 pre-2015 regions.

### Years
- Reference year: 2024 (census year; ONDA has it).
- Pre-COVID baseline: 2019. Growth is measured 2019 → 2024 for air traffic.
- Tourism stops in 2020, so tourism indicators use 2019. 2020 is loaded but is a COVID
  year and is not used for comparisons.

### Zero versus null
- Air traffic: a region with no airport traffic has 0 passengers (no traffic is a real
  value). Today every region has at least one airport in the ONDA data.
- Tourism: Béni Mellal-Khénifra, Guelmim-Oued Noun, Laâyoune-Sakia El Hamra and
  Dakhla-Oued Ed-Dahab have no destination in the source. They get null ("not covered"),
  not 0: their tourism is unmeasured, not absent.

## Consequences
- Tourism pressure (2019) and air traffic (2024) refer to different years; marts must
  label the year of each indicator.
- Tourism indicators exist for 8 of the 12 regions; the other 4 are shown as "no data".
- The two tourism files do not cover the same destinations: Ifrane has beds but no
  overnight stays, so Fès-Meknès stays and beds cover different areas. Ratios such as
  stays per bed are only valid where `n_destinations_nuitees = n_destinations_beds`.
- Small airports can produce extreme growth rates (Béni Mellal: 764 passengers in 2019,
  40,790 in 2024); phase 4 should report absolute values next to growth.
- ONDA refreshes are manual: a new December edition must be saved to the inbox.
- Reuse terms: HCP presents its statistics as freely reusable (open data principle) but
  names no licence; ONDA publishes no terms of use. Raw files stay local (never
  committed), and every published output cites its source.
