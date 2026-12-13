# atlas-ma

Infrastructure access and tourism pressure across Morocco's 12 regions.

**Questions**
- How many hospitals, schools and bus stops are there per 100k inhabitants in each region?
- How far is the average town from the nearest hospital?
- Are tourism and airport traffic growing faster in regions where infrastructure is thin?

**Stack:** Python (uv), PostgreSQL + PostGIS, dbt, Airflow, Docker Compose.
Spark + Sedona come later, as a benchmark.

> Work in progress: phases 1 to 5 done. OSM hospitals, schools, bus stops and settlements
> are assigned to the 12 regions; population (HCP RGPH 2024), airport traffic (ONDA, 2019
> and 2022–2025) and tourism (Ministry of Tourism, 2012–2020) are modelled per region with
> dbt and combined into indicator marts, checked daily, and compared with official
> facility counts. Next: Spark/Sedona benchmark and dashboard.

## Architecture

```mermaid
flowchart LR
    src[Geofabrik OSM<br/>HCP · ONDA · Tourism] --> ingest[Airflow ingest DAGs]
    ingest --> raw[(data/raw<br/>immutable, sha256)]
    raw --> load[Airflow load DAGs]
    load --> rawdb[(PostGIS: raw)]
    rawdb --> dbt[dbt: staging → intermediate → marts]
    dbt --> marts[(marts)]
    quality[data_quality DAG<br/>daily] -. checks .-> raw & dbt
    quality --> qschema[(quality)]
```

DAGs are scheduled by Airflow assets: each runs when the data before it changes. Details,
DAG graph and dbt layers: [docs/architecture.md](docs/architecture.md).

## Outputs

The dbt marts, in the `marts` schema (definitions in
[ADR 0005](docs/decisions/0005-indicator-definitions.md)):

| Mart | One row per | Holds |
|---|---|---|
| `mart_region_indicators` | region | hospitals, schools and bus stops per 100k; town distance to the nearest hospital; air traffic 2019 and 2024; tourism 2014 and 2019 |
| `mart_settlement_hospital_access` | settlement | nearest hospital and straight-line distance, for maps |
| `mart_region_year` | region and year | passengers, overnight stays and hotel beds, 2012–2025 |
| `mart_osm_coverage` | region and category | OSM hospitals and schools against official counts |
| `mart_region_indicators_history` / `_drift` | snapshot and region | key figures per load, and what changed since the previous one |

Facility counts are what OpenStreetMap has mapped, not official figures, and distances
are straight-line, not by road. Example:

```sql
select name_fr, hospitals_per_100k, town_hospital_km_median,
       passengers_growth_2019_2024, nuitees_per_1000_inhabitants_2019
from marts.mart_region_indicators
order by hospitals_per_100k;
```

## Data quality

- **Tests:** every dbt model has tests (about 230 data and unit tests), run by the DAGs that
  build the models and by the daily `data_quality` DAG.
- **Raw files:** `data_quality` re-hashes every file in `data/raw/` against its checksum.
- **Drift:** each new set of raw files gets a snapshot of the key figures. A test warns
  when a region's OSM counts move by more than 20 %, or a published figure for a past year
  changes.
- **Results:** in the `quality` schema (`test_results`, `raw_file_checks`, and the
  failing rows of each test).
- **CI:** lint, unit and integration tests, dbt parse and unit tests, and the DAG imports
  in the Airflow image.

**How complete is OSM?** `mart_osm_coverage` divides the OSM count by the official count.
Hospitals: Ministry of Health, 2024, public hospitals and private clinics. Schools: HCP
yearbook, school year 2021-22, public and private. Data from the 2026-12-11 extract:

| Region | Hospitals OSM / official | Ratio | Schools OSM / official | Ratio |
|---|---|---|---|---|
| Tanger-Tétouan-Al Hoceïma | 61 / 68 | 0.90 | 1,413 / 1,717 | 0.82 |
| L'Oriental | 49 / 48 | 1.02 | 781 / 1,177 | 0.66 |
| Fès-Meknès | 61 / 71 | 0.86 | 618 / 2,105 | 0.29 |
| Rabat-Salé-Kénitra | 64 / 91 | 0.70 | 445 / 2,092 | 0.21 |
| Béni Mellal-Khénifra | 22 / 44 | 0.50 | 124 / 1,166 | 0.11 |
| Casablanca-Settat | 81 / 169 | 0.48 | 661 / 3,298 | 0.20 |
| Marrakech-Safi | 61 / 74 | 0.82 | 292 / 1,958 | 0.15 |
| Drâa-Tafilalet | 22 / 17 | 1.29 | 154 / 916 | 0.17 |
| Souss-Massa | 45 / 34 | 1.32 | 389 / 1,448 | 0.27 |
| Guelmim-Oued Noun | 10 / 6 | 1.67 | 56 / 319 | 0.18 |
| Laâyoune-Sakia El Hamra | 9 / 6 | 1.50 | 28 / 298 | 0.09 |
| Dakhla-Oued Ed-Dahab | 2 / 2 | 1.00 | 23 / 71 | 0.32 |
| **All regions** | 487 / 630 | 0.77 | 4,984 / 16,565 | 0.30 |

OSM has about three quarters of the hospitals but under a third of the schools, and the
gap varies widely by region. Per-capita school figures mostly measure mapping effort.
Ratios above 1 in the south come from military hospitals (outside the Ministry's count)
and mis-tagged objects. The table is a copy of one run (`marts.mart_osm_coverage` has
the current figures). Definitions and caveats:
[ADR 0006](docs/decisions/0006-quality-checks-and-osm-coverage.md).

## Development

```bash
make install   # uv sync + pre-commit hooks
make lint
make test
```

## Run locally

Needs Docker with Compose v2.

```bash
cp .env.example .env   # then edit the values (and set AIRFLOW_UID to `id -u`)
make up                # build and start PostGIS + Airflow, wait until healthy
make test-int          # integration tests against PostGIS
make dag-check         # every DAG imports cleanly
make dag-test DAG=ingest_geofabrik_morocco   # one run: downloads the OSM extract to data/raw/
make dag-test DAG=osm_to_warehouse           # loads it into PostGIS and runs the OSM dbt models
make dag-test DAG=ingest_stats               # downloads HCP + tourism, registers ONDA (see below)
make dag-test DAG=stats_to_warehouse         # loads them into PostGIS and runs the stats dbt models
make dag-test DAG=build_marts                # builds the marts from both branches
make dag-test DAG=data_quality               # raw file checks + all dbt tests, results in `quality`
make dbt-build         # all dbt seeds, models and tests
make dbt-docs          # dbt docs site with lineage, on http://localhost:8081
make down
```

ONDA's site blocks automated downloads. Save its December "Dossier communication" workbooks
from onda.ma by hand as `data/inbox/onda/onda-dossier-YYYY-12.xlsx` (e.g.
`onda-dossier-2025-12.xlsx`) before running `ingest_stats`. Other names make the task fail.

Airflow UI: http://localhost:8080 (credentials from `.env`). PostGIS is on
`localhost:5433` from your machine.

## Data & licenses

See [docs/data_sources.md](docs/data_sources.md). OpenStreetMap data © OpenStreetMap
contributors, available under the ODbL. Tourism data: Ministry of Tourism via data.gov.ma
(ODbL). Population: HCP, RGPH 2024. Air traffic: ONDA. Official facility counts: Ministry of Health
(Santé en chiffres 2024) and HCP (Annuaire statistique du Maroc 2022). Raw data files are not
redistributed in this repository.
