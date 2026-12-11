ARG AIRFLOW_VERSION=3.4.0
FROM apache/airflow:${AIRFLOW_VERSION}-python3.12
ARG AIRFLOW_VERSION
# Keep in step with uv.lock (dev group), so the DAG runs the dbt version tested locally.
ARG DBT_CORE_VERSION=1.12.8
ARG DBT_POSTGRES_VERSION=1.11.0

# dbt gets its own virtualenv: its dependencies would clash with Airflow's constraints.
# Created as root because /opt is not writable by the airflow user; read-only afterwards.
USER root
RUN python -m venv /opt/dbt-venv \
    && /opt/dbt-venv/bin/pip install --no-cache-dir \
        "dbt-core==${DBT_CORE_VERSION}" "dbt-postgres==${DBT_POSTGRES_VERSION}"
USER airflow

# The base image runs as the `airflow` user; pip installs must run as that user.
# Our package is installed editable, so compose can bind-mount src/ over it for live edits.
# The constraints file pins every dependency to the versions Airflow was tested with.
COPY --chown=airflow:0 pyproject.toml README.md /opt/atlas_ma/
COPY --chown=airflow:0 src /opt/atlas_ma/src
RUN pip install --no-cache-dir \
    "apache-airflow==${AIRFLOW_VERSION}" \
    -e /opt/atlas_ma \
    --constraint "${HOME}/constraints.txt"
