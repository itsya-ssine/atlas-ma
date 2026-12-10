# Architecture

TODO (phase 5): diagram.

```
sources ──► Airflow DAGs ──► data/raw (immutable, checksummed)
                │
                ▼
        PostGIS schema `raw` ──► dbt: staging ──► intermediate ──► marts
                                         └──── dbt tests / quality checks
```
