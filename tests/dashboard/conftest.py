"""Fixtures for the dashboard tests.

They need a database where the star schema is built and the dashboard's read-only role
exists (`olist-db create-app-role`, then `olist-dbt build`): the local development database,
or the CI database after its dbt step. Without one they are skipped locally; on CI they fail.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from sqlalchemy.exc import SQLAlchemyError

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "app"))

import db  # noqa: E402  (the dashboard's modules, imported the way Streamlit imports them)
import queries  # noqa: E402
from olist_pipeline.config import get_engine  # noqa: E402


@pytest.fixture(scope="session")
def app_engine():
    try:
        engine = db.create_app_engine()
        with engine.connect() as conn:
            conn.exec_driver_sql("SELECT 1 FROM analytics.fct_order_items LIMIT 1")
    except (db.DashboardError, SQLAlchemyError) as exc:
        reason = (f"dashboard database not ready ({type(exc).__name__}): set APP_DATABASE_URL, "
                  "then run olist-db create-app-role and olist-dbt build")
        if os.environ.get("CI"):
            pytest.fail(reason)
        pytest.skip(reason)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def owner_engine(app_engine):
    """The loader's own connection, for independent cross-checks."""
    engine = get_engine()
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def run():
    """Runs one dashboard query for a selection and returns its rows."""
    def rows(engine, name: str, filters: queries.Filters):
        return db.run_query(engine, queries.SQL[name], filters.params_for(name)).rows
    return rows


@pytest.fixture(scope="session")
def options(app_engine) -> queries.FilterOptions:
    rows = db.run_query(app_engine, queries.SQL["filter_options"], {}).rows
    return queries.FilterOptions.from_rows(rows)


@pytest.fixture(scope="session")
def everything(options) -> queries.Filters:
    """A selection covering the whole loaded period, all states and categories."""
    return queries.Filters(options.months[0], options.months[-1], min_orders=1)
