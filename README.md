# atlas-ma

Infrastructure access and tourism pressure across Morocco's 12 regions.

**Questions**
- How many hospitals, schools and bus stops are there per 100k inhabitants in each region?
- How far is the average town from the nearest hospital?
- Are tourism and airport traffic growing faster in regions where infrastructure is thin?

**Stack:** Python (uv), PostgreSQL + PostGIS, dbt, Airflow, Docker Compose.
Spark + Sedona come later, as a benchmark.

> Work in progress: phases 2 to 4 done. OSM hospitals, schools, bus stops and settlements are
> assigned to the 12 regions; population (HCP RGPH 2024), airport traffic (ONDA, 2019 and
> 2022–2025) and tourism (Ministry of Tourism, 2012–2020) are loaded and modelled per region
> with dbt, and combined into per-region indicator marts.
> Architecture diagram arrives in phase 5.

## Outputs

The dbt marts, in the `marts` schema (definitions in
[ADR 0005](docs/decisions/0005-indicator-definitions.md)):

| Mart | One row per | Holds |
|---|---|---|
| `mart_region_indicators` | region | hospitals, schools and bus stops per 100k; town distance to the nearest hospital; air traffic 2019 and 2024; tourism 2014 and 2019 |
| `mart_settlement_hospital_access` | settlement | nearest hospital and straight-line distance, for maps |
| `mart_region_year` | region and year | passengers, overnight stays and hotel beds, 2012–2025 |

Facility counts are what OpenStreetMap has mapped, not official figures, and distances
are straight-line, not by road. Example:

```sql
select name_fr, hospitals_per_100k, town_hospital_km_median,
       passengers_growth_2019_2024, nuitees_per_1000_inhabitants_2019
from marts.mart_region_indicators
order by hospitals_per_100k;
```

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
make dbt-build         # all dbt seeds, models and tests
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
(ODbL). Population: HCP, RGPH 2024. Air traffic: ONDA. Raw data files are not
redistributed in this repository.
