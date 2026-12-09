"""Database access for the dashboard: one small, shared connection pool for its read-only role.

The dashboard connects only as its own role, from APP_DATABASE_URL: a secret environment
variable on Render, or the git-ignored .env file when run locally. It never sees the loader's
credentials. A connection to any database that is not on this machine must use TLS.

Errors are turned into short messages that are safe to show on the page. The details (which
can include the host or role name) go to the server log only, never to visitors.
"""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from psycopg import errors as pg_errors
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError, DBAPIError, InterfaceError, OperationalError

log = logging.getLogger("olist_dashboard")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})
TLS_MODES = frozenset({"require", "verify-ca", "verify-full"})
STATEMENT_TIMEOUT_MS = 10_000

# The dashboard refuses to start with a login that can do more than read the star schema:
# admin powers, any write privilege, or read access to the source schemas.
ROLE_CHECK = text("""
SELECT
    r.rolsuper OR r.rolcreaterole OR r.rolcreatedb OR r.rolbypassrls AS has_admin_powers,
    EXISTS (
        SELECT 1
        FROM pg_class AS c
        INNER JOIN pg_namespace AS n ON c.relnamespace = n.oid
        WHERE
            n.nspname IN ('olist', 'ingest', 'analytics')
            AND c.relkind IN ('r', 'p', 'v', 'm')
            AND (
                has_table_privilege(c.oid, 'INSERT, UPDATE, DELETE, TRUNCATE')
                OR (n.nspname <> 'analytics' AND has_table_privilege(c.oid, 'SELECT'))
            )
    ) AS has_extra_access
FROM pg_roles AS r
WHERE r.rolname = current_user
""")


class DashboardError(Exception):
    """An error whose message is safe to show to visitors: no host, role or password in it."""


@dataclass(frozen=True)
class QueryResult:
    """Rows from PostgreSQL plus when the query ran and how long it took."""

    rows: pd.DataFrame
    queried_at: datetime  # UTC
    elapsed_ms: float


def app_url() -> URL:
    """The read-only role's connection from APP_DATABASE_URL, with TLS for any remote host."""
    load_dotenv(PROJECT_ROOT / (os.environ.get("OLIST_ENV_FILE") or ".env"), override=False)
    raw = os.environ.get("APP_DATABASE_URL", "").strip()
    if not raw:
        raise DashboardError("The dashboard is not configured yet: APP_DATABASE_URL is not set.")
    try:
        url = make_url(raw)
    except ArgumentError:
        raise DashboardError("APP_DATABASE_URL is not a valid connection string.") from None
    if url.drivername not in ("postgres", "postgresql", "postgresql+psycopg"):
        raise DashboardError("APP_DATABASE_URL must be a PostgreSQL connection string.")
    url = url.set(drivername="postgresql+psycopg")
    if (url.host or "localhost") not in LOCAL_HOSTS and url.query.get("sslmode") not in TLS_MODES:
        url = url.update_query_dict({"sslmode": "require"})
    return url


def create_app_engine(url: URL | None = None) -> Engine:
    """A small pool with health checks, after checking that the login is read-only."""
    engine = create_engine(
        url or app_url(),
        pool_size=2,
        max_overflow=3,
        pool_timeout=15,
        pool_recycle=300,  # hosted databases close idle connections; renew them first
        pool_pre_ping=True,  # replace a dropped connection instead of failing a page view
        connect_args={
            "connect_timeout": 15,
            "application_name": "olist-dashboard",
            # A second line of defence besides the role's own settings: every session is
            # read-only and stops runaway statements.
            "options": "-c default_transaction_read_only=on "
                       f"-c statement_timeout={STATEMENT_TIMEOUT_MS}",
        },
    )
    try:
        with engine.connect() as conn:
            check = conn.execute(ROLE_CHECK).one()
    except Exception:
        engine.dispose()
        raise
    if check.has_admin_powers or check.has_extra_access:
        engine.dispose()
        raise DashboardError("The dashboard's database login can do more than read the star "
                             "schema. Point APP_DATABASE_URL at the read-only role instead.")
    return engine


def run_query(engine: Engine, sql: str, params: dict) -> QueryResult:
    """Run one SELECT with bound parameters; numeric columns come back as floats."""
    queried_at = datetime.now(UTC)
    started = time.perf_counter()
    with engine.connect() as conn:
        result = conn.execute(text(sql), params)
        rows = pd.DataFrame(result.fetchall(), columns=list(result.keys()))
    elapsed_ms = (time.perf_counter() - started) * 1000
    for column in rows.columns:  # PostgreSQL numeric arrives as Decimal
        if rows[column].map(lambda value: isinstance(value, Decimal)).any():
            rows[column] = rows[column].astype(float)
    return QueryResult(rows=rows, queried_at=queried_at, elapsed_ms=elapsed_ms)


def safe_message(exc: BaseException) -> str:
    """A short explanation for visitors. Never includes the exception's own text."""
    if isinstance(exc, DashboardError):
        return str(exc)
    if isinstance(exc, DBAPIError) and isinstance(exc.orig, pg_errors.QueryCanceled):
        return ("The query took longer than 10 seconds and was stopped. "
                "Try a shorter period or fewer filters.")
    if isinstance(exc, (OperationalError, InterfaceError)):
        return ("The database could not be reached. It may be waking up after being idle; "
                "wait a few seconds and press Refresh data.")
    return "The query could not be completed. Press Refresh data to try again."
