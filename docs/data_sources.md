# Data sources

Status: OSM facilities and boundaries verified (phase 2). Fill each remaining row before using the source.

| Source | What | URL | Format | License | Retrieved | Status |
|---|---|---|---|---|---|---|
| Geofabrik | OSM Morocco extract | https://download.geofabrik.de/africa/morocco-latest.osm.pbf | .osm.pbf (~245 MB) | ODbL 1.0 (© OpenStreetMap contributors) | 2026-12-10 (DAG `ingest_geofabrik_morocco`, monthly) | verified: bbox 18.2°W–1.0°W, 20.4°N–36.2°N, covers all 12 regions plus Ceuta and Melilla. Mapping south of 27.67°N is sparse (see ADR 0003) |
| Boundaries | 12 regions (2015 scheme) | OSM `boundary=administrative` + `admin_level=4` relations, taken from the Geofabrik extract above | .osm.pbf | ODbL 1.0 (© OpenStreetMap contributors) | 2026-12-10 | verified: all 12 present and valid, mapped to region codes in `dbt/seeds/regions.csv` by relation id. Areas differ from official figures by a few %, up to ~10 % for Dakhla (coastline drawing) |
| HCP | RGPH 2024 population by region (and commune) | TODO | PDF/Excel | TODO | – | to verify |
| ONDA | Monthly passenger traffic per airport | TODO | PDF/Excel | TODO | – | to verify: history depth, definitions |
| Ministry of Tourism | Arrivals, overnight stays | TODO | Excel/PDF | TODO | – | to verify: regional vs city vs national granularity |

## Open questions to check (from the phase 0 review)

1. ~~Boundaries: whichever source we use must show all 12 regions in the 2015 scheme (see ADR 0001).~~ Verified for OSM admin_level=4 (phase 2).
2. OSM completeness bias: compare OSM counts with official counts (health map, education statistics).
3. ~~Bus stops: probably well mapped only in big cities.~~ Confirmed: 6 or fewer in each of the 3 southern regions. ADR 0003; decide in phase 4.
4. ~~Tag definitions: hospital vs clinic, node vs polygon deduplication.~~ Decided in ADR 0003.
5. Tourism: arrivals are counted at the border (national); overnight stays are by city or province, classified hotels only.
6. Pre-2015 series use 16 regions: decide the time window or build a crosswalk.
7. ONDA: history depth, files being removed from the site (archive raw copies), regions with no airport (NULL vs 0).
8. HCP 2024: format, commune-level availability.
9. COVID break (2020–2021): choose base years for growth.
10. Name spellings (FR/AR): join on codes from the `regions` seed.
11. What counts as a "town", and straight-line vs road distance.
