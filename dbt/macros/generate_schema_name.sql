{#-
    Use the +schema config as the real schema name (staging, intermediate, marts, reference).
    dbt's default would prefix it with the target schema (public_staging, ...), which does not
    match the layer schemas created in docker/postgis/initdb.
-#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
