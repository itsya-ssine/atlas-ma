# atlas-ma

Batch data pipeline measuring infrastructure access (hospitals, schools, bus stops)
and tourism pressure across Morocco's 12 regions (2015 regionalisation).
Portfolio project, built incrementally in phases (see "Phases").

## Architecture
Sources (Geofabrik OSM, boundaries, HCP census, ONDA, Ministry of Tourism)
  → Airflow DAGs download to data/raw/ (immutable, checksummed)
  → Python loaders (src/atlas_ma) write to PostGIS schema `raw`
  → dbt models: `staging` → `intermediate` → `marts`
  → dbt tests + quality checks → docs/dashboard

- Warehouse: PostgreSQL + PostGIS (container `postgis`)
- Orchestration: Airflow 3.x, LocalExecutor, separate metadata DB
- Transformations: dbt-postgres (project in dbt/)
- Everything runs via Docker Compose (docker/compose.yaml)
- Spark + Sedona: phase 6 only, as a benchmark. Never a dependency of the main pipeline.

## Scope
All 12 official regions are included, including Laâyoune-Sakia El Hamra and
Dakhla-Oued Ed-Dahab. See docs/decisions/0001-region-scope.md.

## Layout
- dags/            orchestration only: no parsing/transform logic here
- src/atlas_ma/    Python logic: ingest, osm, geo, stats, quality
- dbt/             dbt project: models/{staging,intermediate,marts}, seeds/ (reference CSVs), tests/
- tests/           pytest: unit/, integration/, fixtures/
- docker/          compose file, images, PostGIS init SQL
- data/            local only, gitignored (raw/, interim/)
- docs/            architecture, data sources & licenses, ADRs (decisions/)
- notebooks/       exploration only; never imported by the pipeline

## Commands
- uv sync                 # install deps into .venv
- make lint               # ruff check + format --check
- make test               # unit tests
- make test-int           # integration tests (needs PostGIS: make up first)
- make up / make down     # start/stop the stack
- make dag-test DAG=<id>  # airflow dags test <id> inside the scheduler container
- make dag-check          # fail on DAG import errors (inside the Airflow container)
- make dbt-build          # dbt build: seeds, models and tests (needs PostGIS: make up first)
- make dbt-docs           # dbt docs site with lineage on :8081 (needs PostGIS)

## Conventions
- Python 3.12, managed with uv. Type hints on public functions.
- ruff for lint + format. No unused code or commented-out blocks.
- SQL (dbt): lowercase keywords, snake_case, CTEs for each logical step, use ref()/source(),
  never hard-coded table names.
- dbt naming: stg_<source>__<entity>, int_<entity>, mart_<entity>. Raw tables: raw.<source>_<entity>.
- Geometries stored in EPSG:4326; distances and areas are computed on `geom::geography`
  (metres on the WGS84 spheroid), never on raw degrees. See docs/decisions/0002-metric-computations.md.
- Region identity: always join on region_code from the dbt seed `regions`, never on names.

## Rules
- Never commit secrets (.env, credentials) or data (data/, *.pbf, *.gpkg, downloaded
  PDFs/Excel). Exceptions: dbt/seeds/ and tests/fixtures/, which must stay small.
- Every task is idempotent: re-running for the same logical date produces the same
  result (delete-then-insert, overwrite partitions, dbt table/incremental with unique_key;
  never blind append).
- Raw files are immutable: a new download is a new file with date + checksum, never overwritten.
- Every transformation has a test: pytest for Python functions, dbt tests for every model.
- Every new source gets an entry in docs/data_sources.md (URL, license, date retrieved).
- One feature branch per phase/task; small commits; CI must pass before merge.
- Git: Claude never stages, commits, pushes, or switches branches. After each
  logical unit of work, stop and give the user the exact git add (explicit
  paths) and commit commands, then wait for confirmation.

## Phases
1. Skeleton: Docker Compose (PostGIS + Airflow), one DAG that downloads a file
2. OSM branch: extract hospitals/schools/bus stops, spatial join to regions
3. Stats branch: load and clean population, ONDA, tourism data
4. Marts: per-region indicators
5. Quality checks and docs (README with architecture diagram)
6. Spark/Sedona benchmark and dashboard
