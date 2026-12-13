# Architecture

TODO (phase 5): diagram.

```
sources ──► Airflow DAGs ──► data/raw (immutable, checksummed)
                │
                ▼
        PostGIS schema `raw` ──► dbt: staging ──► intermediate ──► marts
                                         └──── dbt tests / quality checks
```

## Branches

| Branch | Ingest DAG (asset) | Load + dbt DAG | Raw tables | Intermediate models |
|---|---|---|---|---|
| OSM | `ingest_geofabrik_morocco` (`geofabrik_morocco_osm`) | `osm_to_warehouse` | `raw.osm_features`, `raw.osm_boundaries` | `int_regions`, `int_facilities`, `int_settlements`, `int_settlement_hospital_access` |
| Stats | `ingest_stats` (`hcp_population`, `onda_traffic`, `tourism_stats`) | `stats_to_warehouse` | `raw.hcp_population_legale`, `raw.onda_airport_traffic`, `raw.tourism_nuitees_destination`, `raw.tourism_capacity_destination` | `int_population`, `int_air_traffic`, `int_tourism` |

- Each ingest task updates its asset only when it saves a new raw file, so the load DAG
  runs only for new data.
- ONDA cannot be downloaded automatically: its December workbooks are saved by hand into
  `data/inbox/onda/` (named `onda-dossier-YYYY-12.xlsx`), and `ingest_stats` registers
  them into `data/raw/` like a download.
- Every load replaces the rows of its own source file (idempotent). Several raw files of
  one source can coexist in `raw`; dbt staging picks the latest (for ONDA, the newest
  edition per year).
- Reference seeds (`dbt/seeds/`): `regions`, `provinces`, `airports`,
  `onda_airport_labels`, `tourism_destinations`. Every join to a region goes through
  `region_code`.

## Marts

The marts join both branches, so they have their own DAG. When a branch's `dbt_build`
succeeds, it updates that branch's asset (`osm_models` or `stats_models`). `build_marts`
runs after either one and builds `models/marts` with its tests.

```
osm_to_warehouse   ──(osm_models)────┐
                                     ├──► build_marts
stats_to_warehouse ──(stats_models)──┘
```

| Mart | Grain | Use |
|---|---|---|
| `mart_region_indicators` | region (12 rows) | facilities per 100k, town distance to the nearest hospital, air traffic 2019/2024, tourism 2014/2019 |
| `mart_settlement_hospital_access` | settlement (city, town, village) | maps: each settlement with its nearest hospital and distance |
| `mart_region_year` | region × year (2012–2025) | charts: passengers, overnight stays, beds |

Definitions (towns, distances, years, nulls): ADR 0005. `build_marts` fails on a missing
relation until both branch DAGs have run once.
