"""The dashboard's database access: read-only role, no source tables, TLS, safe errors."""

from __future__ import annotations

import pytest
from psycopg import errors as pg_errors
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, OperationalError

import db
from olist_pipeline.config import database_url

MART_TABLES = ("dim_customers", "dim_dates", "dim_products", "dim_sellers", "fct_order_items")
REFUSED = (pg_errors.ReadOnlySqlTransaction, pg_errors.InsufficientPrivilege)


@pytest.mark.parametrize("statement", [
    "INSERT INTO analytics.dim_dates (date_day) VALUES ('2030-01-01')",
    "UPDATE analytics.fct_order_items SET item_price = 0",
    "DELETE FROM analytics.dim_customers",
    "TRUNCATE analytics.dim_products",
    "DROP TABLE analytics.dim_sellers",
    "CREATE TABLE analytics.extra (id integer)",
])
def test_role_cannot_change_anything(app_engine, statement):
    with app_engine.connect() as conn:
        with pytest.raises(DBAPIError) as caught:
            conn.exec_driver_sql(statement)
        conn.rollback()
    assert isinstance(caught.value.orig, REFUSED)


def test_privileges_not_just_read_only_mode_block_writes(app_engine):
    with app_engine.connect() as conn:
        conn.exec_driver_sql("SET SESSION default_transaction_read_only = off")
        conn.commit()
        with pytest.raises(DBAPIError) as caught:
            conn.exec_driver_sql("DELETE FROM analytics.fct_order_items")
        conn.rollback()
        conn.exec_driver_sql("RESET default_transaction_read_only")
        conn.commit()
    assert isinstance(caught.value.orig, pg_errors.InsufficientPrivilege)


def test_role_cannot_read_source_tables_or_staging_views(app_engine, owner_engine):
    with owner_engine.connect() as conn:
        hidden = conn.execute(text("""
            SELECT schemaname || '.' || tablename FROM pg_tables
            WHERE schemaname IN ('olist', 'ingest')
            UNION ALL
            SELECT schemaname || '.' || viewname FROM pg_views WHERE schemaname = 'analytics'
        """)).scalars().all()
    assert hidden
    with app_engine.connect() as conn:
        for name in hidden:
            with pytest.raises(DBAPIError) as caught:
                conn.exec_driver_sql(f"SELECT 1 FROM {name} LIMIT 1")
            conn.rollback()
            assert isinstance(caught.value.orig, pg_errors.InsufficientPrivilege), name


def test_role_reads_the_five_mart_tables_with_safe_settings(app_engine):
    with app_engine.connect() as conn:
        for table in MART_TABLES:
            assert conn.execute(text("SELECT has_table_privilege(:t, 'SELECT')"),
                                {"t": f"analytics.{table}"}).scalar_one(), table
        assert conn.execute(text("SHOW default_transaction_read_only")).scalar_one() == "on"
        assert conn.execute(text("SHOW statement_timeout")).scalar_one() == "10s"
        powers = conn.execute(text("""
            SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls
            FROM pg_roles WHERE rolname = current_user""")).scalar_one()
    assert powers is False


def test_dashboard_refuses_the_loader_login(app_engine):
    with pytest.raises(db.DashboardError):
        db.create_app_engine(database_url())


@pytest.mark.parametrize(("given", "expected"), [
    ("postgresql://u:p@db.example.com/olist", "require"),
    ("postgresql://u:p@db.example.com/olist?sslmode=disable", "require"),
    ("postgresql://u:p@db.example.com/olist?sslmode=prefer", "require"),
    ("postgresql://u:p@db.example.com/olist?sslmode=verify-full", "verify-full"),
    ("postgresql://u:p@localhost:5432/olist", None),
])
def test_remote_connections_require_tls(monkeypatch, given, expected):
    monkeypatch.setenv("APP_DATABASE_URL", given)
    assert db.app_url().query.get("sslmode") == expected


@pytest.mark.parametrize("value", ["", "not a url", "mysql://u:p@localhost/olist"])
def test_missing_or_wrong_setting_gives_a_safe_error(monkeypatch, value):
    monkeypatch.setenv("APP_DATABASE_URL", value)
    with pytest.raises(db.DashboardError):
        db.app_url()


def test_error_messages_hide_connection_details():
    failure = OperationalError("SELECT 1", {}, Exception(
        'connection to server at "db.internal.example" failed: password authentication failed '
        'for user "olist_app"'))
    message = db.safe_message(failure)
    for secret in ("db.internal.example", "olist_app", "password", "SELECT"):
        assert secret not in message


def test_slow_queries_are_stopped_with_a_clear_message(app_engine):
    with app_engine.connect() as conn:
        conn.exec_driver_sql("SET LOCAL statement_timeout = '50ms'")
        with pytest.raises(DBAPIError) as caught:
            conn.exec_driver_sql("SELECT pg_sleep(1)")
        conn.rollback()
    assert isinstance(caught.value.orig, pg_errors.QueryCanceled)
    assert "took longer than 10 seconds" in db.safe_message(caught.value)
