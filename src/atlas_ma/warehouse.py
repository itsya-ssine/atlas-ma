"""Connection to the PostGIS warehouse, configured by the WAREHOUSE_* environment variables.

Defaults match .env.example as seen from the host. Inside Docker, compose sets
WAREHOUSE_HOST=postgis and WAREHOUSE_PORT=5432.
"""

import os

import psycopg


def connect(connect_timeout: int = 5) -> psycopg.Connection:
    """Open a new connection to the warehouse. The caller owns (and closes) it."""
    return psycopg.connect(
        host=os.environ.get("WAREHOUSE_HOST", "localhost"),
        port=int(os.environ.get("WAREHOUSE_PORT", "5433")),
        dbname=os.environ.get("WAREHOUSE_DB", "atlas"),
        user=os.environ.get("WAREHOUSE_USER", "atlas"),
        password=os.environ.get("WAREHOUSE_PASSWORD", ""),
        connect_timeout=connect_timeout,
    )
