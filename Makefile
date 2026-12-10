.PHONY: install lint format test test-int up down ps logs dag-test dbt-build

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

test-int:
	@echo "TODO (phase 1): integration tests against PostGIS" && exit 1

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

dbt-build:
	@echo "TODO (phase 2): dbt build --project-dir dbt" && exit 1
