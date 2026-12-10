ARG AIRFLOW_VERSION=3.4.0
FROM apache/airflow:${AIRFLOW_VERSION}-python3.12
ARG AIRFLOW_VERSION

# The base image runs as the `airflow` user; pip installs must run as that user.
# Our package is installed editable, so compose can bind-mount src/ over it for live edits.
# The constraints file pins every dependency to the versions Airflow was tested with.
COPY --chown=airflow:0 pyproject.toml README.md /opt/atlas_ma/
COPY --chown=airflow:0 src /opt/atlas_ma/src
RUN pip install --no-cache-dir \
    "apache-airflow==${AIRFLOW_VERSION}" \
    -e /opt/atlas_ma \
    --constraint "${HOME}/constraints.txt"
