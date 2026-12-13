.PHONY: install lint format test test-int up down ps logs dag-test dag-check dbt-build dbt-docs

COMPOSE = docker compose --env-file .env -f docker/compose.yaml

install:
	uv sync
	uv run pre-commit install

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff check --fix .
	uv run ruff format .

test:
	uv run pytest -m "not integration"

test-int: .env  ## integration tests against the running PostGIS (make up first)
	set -a && . ./.env && set +a && uv run pytest -m integration

.env:
	@echo "Missing .env: run 'cp .env.example .env' first." && exit 1

up: .env  ## build images, start the stack, wait until every service is healthy
	$(COMPOSE) up -d --build --wait

down: .env  ## stop the stack (volumes are kept)
	$(COMPOSE) down

ps: .env
	$(COMPOSE) ps -a

logs: .env  ## follow logs, e.g. make logs SERVICE=airflow-scheduler
	$(COMPOSE) logs -f $(SERVICE)

dag-test: .env  ## run one DAG run in-process, e.g. make dag-test DAG=ingest_geofabrik_morocco
	@test -n "$(DAG)" || (echo "Usage: make dag-test DAG=<dag_id>" && exit 1)
	$(COMPOSE) exec airflow-scheduler airflow dags test $(DAG)

dag-check: .env  ## fail if any DAG has an import error (runs inside the Airflow container)
	$(COMPOSE) exec -T airflow-scheduler python - < tests/dags/check_dag_integrity.py

DBT = set -a && . ./.env && set +a && uv run dbt

dbt-build: .env  ## seeds + models + tests against the running PostGIS (make up first)
	$(DBT) build --project-dir dbt --profiles-dir dbt

dbt-docs: .env  ## generate the dbt docs site (models, columns, lineage) and serve it on :8081
	$(DBT) docs generate --project-dir dbt --profiles-dir dbt
	$(DBT) docs serve --project-dir dbt --profiles-dir dbt --port 8081 --no-browser
