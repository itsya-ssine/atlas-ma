# Data sources

Status: all sources verified (OSM in phase 2, statistics in phase 3). Raw copies are kept in
`data/raw/` (immutable, checksummed) and are never committed.

| Source | What | URL | Format | License | Retrieved | Status |
|---|---|---|---|---|---|---|
| Geofabrik | OSM Morocco extract | https://download.geofabrik.de/africa/morocco-latest.osm.pbf | .osm.pbf (~245 MB) | ODbL 1.0 (© OpenStreetMap contributors) | 2026-12-10 (DAG `ingest_geofabrik_morocco`, monthly) | verified: bbox 18.2°W–1.0°W, 20.4°N–36.2°N, covers all 12 regions plus Ceuta and Melilla. Mapping south of 27.67°N is sparse (see ADR 0003) |
| Boundaries | 12 regions (2015 scheme) | OSM `boundary=administrative` + `admin_level=4` relations, taken from the Geofabrik extract above | .osm.pbf | ODbL 1.0 (© OpenStreetMap contributors) | 2026-12-10 | verified: all 12 present and valid, mapped to region codes in `dbt/seeds/regions.csv` by relation id. Areas differ from official figures by a few %, up to ~10 % for Dakhla (coastline drawing) |
| HCP | RGPH 2024 legal population, national / region / province / commune, by milieu | https://www.hcp.ma/file/242341/ ("Population légale … RGPH 2024", Excel) | .xlsx, 1 sheet | No named licence. HCP describes its statistical data (BDS database) as "téléchargeables et en libre réutilisation" and its Excel downloads as meant for reuse (open data principle); cited as "Source: HCP, RGPH 2024" | 2026-12-12 (DAG `ingest_stats`, monthly) | verified: 12 regions, 75 provinces, 1,503 communes; every level adds up to the published 36,828,330. The sheet repeats blocks; see `atlas_ma/stats/hcp.py` |
| ONDA | Full-year commercial passengers per airport (December "Dossier communication" year-to-date columns) | https://www.onda.ma (statistics section). Bot check (HTTP 403) blocks automated downloads: saved by hand as `data/inbox/onda/onda-dossier-YYYY-12.xlsx`, registered by `ingest_stats` | .xlsx | No terms of use found (site and web search, 2026-12-12); publicly published statistics, cited as "Source: ONDA". Raw files not redistributed | 2026-12-12 (editions 2023-12 and 2025-12) | verified: years 2019, 2022–2025, 21–22 airports; airports add up exactly to the TOTAL row; the 2025 total (36,359,003) matches ONDA's announced 36.3 million. Each year is taken from the newest edition (ADR 0004) |
| Ministry of Tourism | Overnight stays and classified hotel beds by tourist destination, 2012–2020 | data.gov.ma datasets [d9ed90a8…](https://data.gov.ma/data/fr/dataset/d9ed90a8-96d3-44fe-b2e0-b78fe92344b5) (nuitées) and [7e936358…](https://data.gov.ma/data/fr/dataset/7e936358-4257-4caa-bf0d-e93964b552b3) (capacity) | .xlsx | ODbL | 2026-12-12 (DAG `ingest_stats`, monthly) | verified: 12 destinations (nuitées), 13 (capacity), no "other" row; 4 regions are not covered (ADR 0004). data.gov.ma refuses the default httpx user agent |

## Open questions to check (from the phase 0 review)

1. ~~Boundaries: whichever source we use must show all 12 regions in the 2015 scheme (see ADR 0001).~~ Verified for OSM admin_level=4 (phase 2).
2. OSM completeness bias: compare OSM counts with official counts (health map, education statistics). Deferred to phase 5 (quality checks); marts label their counts as OSM (ADR 0005).
3. ~~Bus stops: probably well mapped only in big cities.~~ Confirmed: 6 or fewer in each of the 3 southern regions. ADR 0003; decide in phase 4.
4. ~~Tag definitions: hospital vs clinic, node vs polygon deduplication.~~ Decided in ADR 0003.
5. ~~Tourism granularity.~~ Overnight stays and beds by destination (12–13 tourist areas), classified accommodation only, 2012–2020. Mapped to regions by a seed. ADR 0004.
6. ~~Pre-2015 series use 16 regions.~~ No crosswalk needed: the tourism series is by destination, which the seed maps straight to the 2015 regions. ADR 0004.
7. ~~ONDA history, archiving, regions without an airport.~~ December editions give 2019 and 2022–2025; raw copies are archived in `data/raw/`; no traffic = 0 passengers (every region has an airport). ADR 0004.
8. ~~HCP 2024 format.~~ One Excel sheet with commune-level rows and geographic codes.
9. ~~COVID break.~~ Reference year 2024, pre-COVID baseline 2019. ADR 0004.
10. Name spellings (FR/AR): join on codes from the `regions` seed.
11. ~~What counts as a "town", and straight-line vs road distance.~~ Town = OSM `place=city|town`, villages as a side figure; straight-line geodesic distance to the nearest hospital in any region. ADR 0005.
