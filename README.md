# atlas-ma

Infrastructure access and tourism pressure across Morocco's 12 regions.

**Questions**
- How many hospitals, schools and bus stops are there per 100k inhabitants in each region?
- How far is the average town from the nearest hospital?
- Are tourism and airport traffic growing faster in regions where infrastructure is thin?

**Stack:** Python (uv), PostgreSQL + PostGIS, dbt, Airflow, Docker Compose.
Spark + Sedona come later, as a benchmark.

> Work in progress: phase 0 (project setup). Architecture diagram and run instructions
> arrive in phases 1 and 5.

## Development

```bash
make install   # uv sync + pre-commit hooks
make lint
make test
```

## Data & licenses

See [docs/data_sources.md](docs/data_sources.md). OpenStreetMap data © OpenStreetMap
contributors, available under the ODbL.
