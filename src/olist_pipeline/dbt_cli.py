"""Run dbt on the analytics project with the same connection settings as the loader.

    uv run olist-dbt build              # models and tests (the default)
    uv run olist-dbt test
    uv run olist-dbt docs generate

The connection comes from .env or the environment (DATABASE_URL or the PG* variables), so dbt
and the Python loader always point at the same database. The dbt project and its
profiles.yml live in dbt/.
"""

from __future__ import annotations

import os
import sys

from .config import PROJECT_ROOT, app_database_url, database_url

DBT_DIR = PROJECT_ROOT / "dbt"


def export_connection() -> None:
    """Expose the resolved connection as the PG* variables that dbt/profiles.yml reads.

    Also passes on the name of the dashboard's read-only role (from APP_DATABASE_URL), which
    the mart tables are granted to as they are built.
    """
    app_url = app_database_url()
    if app_url is not None:
        os.environ["OLIST_APP_ROLE"] = app_url.username
    url = database_url()
    values = {
        "PGHOST": url.host,
        "PGPORT": str(url.port or 5432),
        "PGUSER": url.username,
        "PGPASSWORD": url.password or "",
        "PGDATABASE": url.database,
        "PGSSLMODE": url.query.get("sslmode") or os.environ.get("PGSSLMODE") or "prefer",
    }
    os.environ.update({name: value for name, value in values.items() if value is not None})
    os.environ.setdefault("DBT_SEND_ANONYMOUS_USAGE_STATS", "false")


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv) or ["build"]
    export_connection()
    from dbt.cli.main import dbtRunner  # imported here because dbt is slow to import

    result = dbtRunner().invoke(
        [*args, "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)]
    )
    return 0 if result.success else 1


if __name__ == "__main__":
    raise SystemExit(main())
