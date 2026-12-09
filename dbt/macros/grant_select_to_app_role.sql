{#
  Grants for the dashboard's read-only role. dbt recreates each mart table on every build,
  which drops earlier grants, so they are given again on every build:
  - grant_select_to_app_role(): post-hook on each mart table, SELECT on the table just built;
  - grant_schema_usage_to_app_role(): on-run-end, USAGE on the schema, once per run (running
    it from the post-hooks would make parallel threads update the schema at the same time).
  The role comes from APP_DATABASE_URL (olist-dbt passes its name in OLIST_APP_ROLE). Nothing
  happens if that role does not exist yet, for example in a fresh local database;
  `uv run olist-db create-app-role` creates it.
#}
{% macro grant_select_to_app_role() %}
    {%- set role = env_var('OLIST_APP_ROLE', 'olist_app') -%}
    DO $grant$
    BEGIN
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{{ role }}') THEN
            EXECUTE format('GRANT SELECT ON TABLE %s TO %I', '{{ this }}', '{{ role }}');
        END IF;
    END
    $grant$
{% endmacro %}

{% macro grant_schema_usage_to_app_role() %}
    {%- set role = env_var('OLIST_APP_ROLE', 'olist_app') -%}
    DO $grant$
    BEGIN
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{{ role }}')
            AND EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = '{{ target.schema }}') THEN
            EXECUTE format('GRANT USAGE ON SCHEMA %I TO %I', '{{ target.schema }}', '{{ role }}');
        END IF;
    END
    $grant$
{% endmacro %}
