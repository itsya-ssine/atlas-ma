.PHONY: install lint format test test-int up down dag-test dbt-build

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

up:
	@echo "TODO (phase 1): docker compose -f docker/compose.yaml up -d" && exit 1

down:
	@echo "TODO (phase 1): docker compose -f docker/compose.yaml down" && exit 1

dag-test:
	@echo "TODO (phase 1): airflow dags test $(DAG)" && exit 1

dbt-build:
	@echo "TODO (phase 2): dbt build --project-dir dbt" && exit 1
