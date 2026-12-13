# Architecture

```mermaid
flowchart LR
    subgraph sources[Sources]
        geofabrik[Geofabrik OSM extract]
        hcp[HCP RGPH 2024]
        onda[ONDA workbooks<br/>saved by hand]
        tourism[Ministry of Tourism<br/>data.gov.ma]
    end

    subgraph airflow[Airflow DAGs]
        ingest_osm[ingest_geofabrik_morocco]
        ingest_stats[ingest_stats]
        osm_wh[osm_to_warehouse]
        stats_wh[stats_to_warehouse]
        marts_dag[build_marts]
        quality_dag[data_quality<br/>daily]
    end

    raw_files[(data/raw<br/>immutable, sha256)]

    subgraph postgis[PostGIS warehouse]
        raw_schema[(raw)]
        dbt_layers[(dbt: staging → intermediate → marts)]
        quality_schema[(quality)]
    end

    geofabrik --> ingest_osm
    hcp & onda & tourism --> ingest_stats
    ingest_osm & ingest_stats --> raw_files
    raw_files --> osm_wh & stats_wh
    osm_wh & stats_wh --> raw_schema --> dbt_layers
    marts_dag --> dbt_layers
    raw_files -. integrity .-> quality_dag
    dbt_layers -. dbt test .-> quality_dag
    quality_dag --> quality_schema
```

Each DAG only orchestrates: download and parsing live in `src/atlas_ma`, SQL in `dbt/`.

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

```mermaid
flowchart LR
    ingest_osm[ingest_geofabrik_morocco] -- geofabrik_morocco_osm --> osm_wh[osm_to_warehouse]
    ingest_stats -- "hcp_population<br/>onda_traffic<br/>tourism_stats" --> stats_wh[stats_to_warehouse]
    osm_wh -- osm_models --> build_marts
    stats_wh -- stats_models --> build_marts
```

Arrows are Airflow assets: a DAG runs when a task of the DAG before it updates the asset.

| Mart | Grain | Use |
|---|---|---|
| `mart_region_indicators` | region (12 rows) | facilities per 100k, town distance to the nearest hospital, air traffic 2019/2024, tourism 2014/2019 |
| `mart_settlement_hospital_access` | settlement (city, town, village) | maps: each settlement with its nearest hospital and distance |
| `mart_region_year` | region × year (2012–2025) | charts: passengers, overnight stays, beds |
| `mart_osm_coverage` | region × category (hospital, school) | OSM count vs official count, coverage ratio (ADR 0006) |
| `mart_region_indicators_history` | input files × region | incremental: one snapshot per new set of raw files |
| `mart_region_indicators_drift` | region | latest snapshot vs previous one, drift flags |

Definitions (towns, distances, years, nulls): ADR 0005. `build_marts` fails on a missing
relation until both branch DAGs have run once.

## dbt layers

```mermaid
flowchart LR
    subgraph raw_s[raw]
        osm_raw[osm_features<br/>osm_boundaries]
        stats_raw[hcp, onda,<br/>tourism tables]
    end
    subgraph reference[reference: seeds]
        seeds[regions, provinces, airports,<br/>labels, destinations,<br/>official counts]
    end
    subgraph staging
        stg[stg_source__entity<br/>latest raw file, renamed, typed]
    end
    subgraph intermediate
        int_osm[int_regions, int_facilities,<br/>int_settlements,<br/>int_settlement_hospital_access]
        int_stats[int_population,<br/>int_air_traffic, int_tourism]
    end
    subgraph marts
        mart[mart_region_indicators<br/>mart_settlement_hospital_access<br/>mart_region_year<br/>mart_osm_coverage]
        hist[mart_region_indicators_history<br/>→ _drift]
    end
    osm_raw & stats_raw --> stg
    stg --> int_osm & int_stats
    seeds --> int_osm & int_stats & mart
    int_osm & int_stats --> mart --> hist
```

Every join to a region goes through `region_code` from the `regions` seed. Lineage down
to the column: `make dbt-docs`.

## Quality

| Check | Where | On failure |
|---|---|---|
| dbt data and unit tests | every DAG that runs dbt, and `data_quality` daily | task fails |
| Drift between loads (`assert_indicator_drift_within_bounds`) | dbt test on `mart_region_indicators_drift` | warning |
| Raw file integrity | `data_quality` → `atlas_ma.quality.raw_integrity` | task fails |
| DAG imports | `make dag-check`, CI job `dags` | CI fails |

The `quality` schema holds:
- `test_results`: one row per dbt test per `data_quality` run;
- `raw_file_checks`: one row per raw file per run;
- one table per data test with its failing rows (dbt `store_failures`).

Details and thresholds: ADR 0006.
