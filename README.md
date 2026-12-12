# atlas-ma

Infrastructure access and tourism pressure across Morocco's 12 regions.

**Questions**
- How many hospitals, schools and bus stops are there per 100k inhabitants in each region?
- How far is the average town from the nearest hospital?
- Are tourism and airport traffic growing faster in regions where infrastructure is thin?

**Stack:** Python (uv), PostgreSQL + PostGIS, dbt, Airflow, Docker Compose.
Spark + Sedona come later, as a benchmark.

> Work in progress: phases 2 and 3 done. OSM hospitals, schools, bus stops and settlements are
> assigned to the 12 regions; population (HCP RGPH 2024), airport traffic (ONDA, 2019 and
> 2022–2025) and tourism (Ministry of Tourism, 2012–2020) are loaded and modelled per region
> with dbt.
> Architecture diagram arrives in phase 5.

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
