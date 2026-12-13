"""Assets shared between DAGs: a producer DAG lists one in a task's outlets, and a
consumer DAG uses it as its schedule, so it runs after each update of that data.
"""

from airflow.sdk import Asset

GEOFABRIK_MOROCCO_OSM = Asset("geofabrik_morocco_osm")
HCP_POPULATION = Asset("hcp_population")
ONDA_TRAFFIC = Asset("onda_traffic")
TOURISM_STATS = Asset("tourism_stats")
# Updated when a branch's dbt models have been rebuilt; build_marts runs after either.
OSM_MODELS = Asset("osm_models")
STATS_MODELS = Asset("stats_models")
