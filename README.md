# atlas-ma

Infrastructure access and tourism pressure across Morocco's 12 regions.

**Questions**
- How many hospitals, schools and bus stops are there per 100k inhabitants in each region?
- How far is the average town from the nearest hospital?
- Are tourism and airport traffic growing faster in regions where infrastructure is thin?

**Stack:** Python (uv), PostgreSQL + PostGIS, dbt, Airflow, Docker Compose.
Spark + Sedona come later, as a benchmark.

> Work in progress: phase 2 done (OSM hospitals, schools, bus stops and settlements assigned to
> the 12 regions, modelled with dbt).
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
make dbt-build         # all dbt seeds, models and tests
make down
```

Airflow UI: http://localhost:8080 (credentials from `.env`). PostGIS is on
`localhost:5433` from your machine.

## Data & licenses

See [docs/data_sources.md](docs/data_sources.md). OpenStreetMap data © OpenStreetMap
contributors, available under the ODbL.
