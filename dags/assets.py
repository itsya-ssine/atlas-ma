"""Assets shared between DAGs: a producer DAG lists one in a task's outlets, and a
consumer DAG uses it as its schedule, so it runs after each update of that data.
"""

from airflow.sdk import Asset

GEOFABRIK_MOROCCO_OSM = Asset("geofabrik_morocco_osm")
