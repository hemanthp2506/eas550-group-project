"""Database setup commands: create the schema from sql/schema.sql, rebuild it, or set up the
dashboard's read-only role.

    uv run olist-db init [--create-database]   # empty database -> schema
    uv run olist-db reset --yes                 # DROP both schemas, then init (destroys data)
    uv run olist-db create-app-role             # read-only login for the dashboard
"""

from __future__ import annotations

import argparse

import psycopg
from psycopg import sql
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError, ProgrammingError

from .config import SCHEMA_SQL, app_database_url, database_url, describe, get_engine

SCHEMAS = ("olist", "ingest")
ANALYTICS_SCHEMA = "analytics"
# The only objects the dashboard may read: the star schema built by dbt.
APP_TABLES = ("dim_customers", "dim_dates", "dim_products", "dim_sellers", "fct_order_items")


def apply_schema(engine: Engine) -> None:
    """Execute sql/schema.sql in a single transaction (all objects or none)."""
    ddl = SCHEMA_SQL.read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.execution_options(no_parameters=True).exec_driver_sql(ddl)


def schema_exists(engine: Engine) -> bool:
    with engine.connect() as conn:
        found = conn.execute(
            text("SELECT count(*) FROM pg_namespace WHERE nspname = ANY(:names)"),
            {"names": list(SCHEMAS)},
        ).scalar_one()
    return found > 0


def create_database_if_missing(name: str) -> bool:
    """CREATE DATABASE needs autocommit and a connection to another database."""
    admin = get_engine(database="postgres", isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": name}
            ).first()
            if exists:
                return False
            quoted = conn.dialect.identifier_preparer.quote(name)
            conn.exec_driver_sql(f"CREATE DATABASE {quoted}")
            return True
    finally:
        admin.dispose()


def drop_schemas(engine: Engine) -> None:
    with engine.begin() as conn:
        for schema in SCHEMAS:
            conn.exec_driver_sql(f"DROP SCHEMA IF EXISTS {schema} CASCADE")


def create_app_role(engine: Engine, role: str, password: str) -> dict:
    """Create or update the dashboard's login role and give it read access to the star schema only.

    The role can log in and SELECT from the five mart tables, nothing else: no access to the
    olist or ingest schemas or to the staging views, read-only by default, 10-second statement
    timeout. The password is hashed on this machine (SCRAM-SHA-256) before it is sent, so it does
    not reach the server, or its logs, in plain text. A host that refuses pre-hashed passwords
    (for example one that checks password strength) gets it over the encrypted connection
    instead. Neon refuses only when the transaction commits, so the whole setup is tried again
    in a new transaction. dbt re-grants SELECT after every rebuild
    (dbt/macros/grant_select_to_app_role.sql).
    """
    try:
        return _set_up_app_role(engine, role, password, prehash=True)
    except (psycopg.Error, DBAPIError):
        # Nothing from the refused attempt was kept, so start again with the password itself.
        return _set_up_app_role(engine, role, password, prehash=False)


def _set_up_app_role(engine: Engine, role: str, password: str, prehash: bool) -> dict:
    """One attempt at create_app_role in a single transaction, with the password pre-hashed or not."""
    with engine.begin() as conn:
        pg = conn.connection.driver_connection  # the psycopg connection, same transaction
        database = conn.execute(text("SELECT current_database()")).scalar_one()
        existing = conn.execute(
            text("SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls "
                 "FROM pg_roles WHERE rolname = :role"), {"role": role}).first()
        if existing is not None and existing[0]:
            raise SystemExit(f"Role {role!r} already exists with extra powers; choose another name.")
        schemas = set(conn.execute(text("SELECT nspname FROM pg_namespace")).scalars())
        tables = conn.execute(
            text("SELECT c.relname FROM pg_class AS c JOIN pg_namespace AS n ON n.oid = c.relnamespace "
                 "WHERE n.nspname = :schema AND c.relkind IN ('r', 'p') AND c.relname = ANY(:tables) "
                 "ORDER BY c.relname"),
            {"schema": ANALYTICS_SCHEMA, "tables": list(APP_TABLES)},
        ).scalars().all()

        ident = sql.Identifier(role)
        login = sql.SQL("{} ROLE {} WITH LOGIN PASSWORD {}")
        verb = sql.SQL("CREATE" if existing is None else "ALTER")
        secret = password
        if prehash:
            secret = pg.pgconn.encrypt_password(password.encode(), role.encode(),
                                                b"scram-sha-256").decode()
        statements = [
            sql.SQL("ALTER ROLE {} SET default_transaction_read_only = on").format(ident),
            sql.SQL("ALTER ROLE {} SET statement_timeout = '10s'").format(ident),
            sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(sql.Identifier(database), ident),
        ]
        for schema in (*SCHEMAS, ANALYTICS_SCHEMA):
            if schema in schemas:  # start from nothing, then grant exactly what the dashboard needs
                statements.append(sql.SQL("REVOKE ALL ON ALL TABLES IN SCHEMA {} FROM {}").format(
                    sql.Identifier(schema), ident))
                statements.append(sql.SQL("REVOKE ALL ON SCHEMA {} FROM {}").format(
                    sql.Identifier(schema), ident))
        if ANALYTICS_SCHEMA in schemas:
            statements.append(sql.SQL("GRANT USAGE ON SCHEMA {} TO {}").format(
                sql.Identifier(ANALYTICS_SCHEMA), ident))
        for table in tables:
            statements.append(sql.SQL("GRANT SELECT ON TABLE {}.{} TO {}").format(
                sql.Identifier(ANALYTICS_SCHEMA), sql.Identifier(table), ident))
        with pg.cursor() as cur:
            cur.execute(login.format(verb, ident, sql.Literal(secret)))
            for statement in statements:
                cur.execute(statement)
    return {"created": existing is None, "database": database, "tables": list(tables),
            "missing": [t for t in APP_TABLES if t not in tables], "hashed": prehash}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="olist-db", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="create the olist and ingest schemas in an empty database")
    init.add_argument("--create-database", action="store_true",
                      help="create the target database first if it does not exist")
    reset = sub.add_parser("reset", help="drop the olist and ingest schemas and recreate them")
    reset.add_argument("--yes", action="store_true", help="confirm that all loaded data is deleted")
    sub.add_parser("create-app-role",
                   help="create or update the dashboard's read-only role named in APP_DATABASE_URL")
    args = parser.parse_args(argv)

    if args.command == "create-app-role":
        return run_create_app_role()

    url = database_url()
    if args.command == "init" and args.create_database:
        created = create_database_if_missing(url.database)
        print(f"database {url.database!r}: {'created' if created else 'already exists'}")

    engine = get_engine()
    try:
        if args.command == "reset":
            if not args.yes:
                parser.error("reset deletes all loaded data; re-run with --yes to confirm")
            drop_schemas(engine)
            print("dropped schemas: " + ", ".join(SCHEMAS))
        elif schema_exists(engine):
            print(f"{describe(url)} already has the olist/ingest schemas; "
                  "use 'olist-db reset --yes' to rebuild (this deletes loaded data).")
            return 1
        try:
            apply_schema(engine)
        except ProgrammingError as exc:
            print(f"schema.sql failed: {exc.orig}")
            return 1
        print(f"applied {SCHEMA_SQL.name} to {describe(url)}")
        return 0
    finally:
        engine.dispose()


def run_create_app_role() -> int:
    app_url = app_database_url()
    if app_url is None or not app_url.password:
        raise SystemExit("Set APP_DATABASE_URL (user name and password of the dashboard's role) "
                         "in .env first; see .env.example.")
    url = database_url()  # the owner/loader connection does the granting
    if app_url.username == url.username:
        raise SystemExit("APP_DATABASE_URL must use its own role, not the loader's.")
    engine = get_engine()
    try:
        result = create_app_role(engine, app_url.username, app_url.password)
    except (DBAPIError, psycopg.Error) as exc:
        print(f"could not set up role {app_url.username!r}: {getattr(exc, 'orig', exc)}")
        return 1
    finally:
        engine.dispose()
    print(f"role {app_url.username!r} {'created' if result['created'] else 'updated'} "
          f"in database {result['database']!r}: login, read-only by default, 10 s statement timeout")
    if not result["hashed"]:
        print("this host does not accept pre-hashed passwords; the password was sent over the "
              "encrypted connection and hashed by the server")
    if result["tables"]:
        print(f"SELECT granted on {ANALYTICS_SCHEMA}.{{{', '.join(result['tables'])}}}; "
              "no access to the olist and ingest schemas or the staging views")
    if result["missing"]:
        print(f"not built yet: {', '.join(result['missing'])}. Run 'uv run olist-dbt build'; "
              "dbt grants SELECT on them to this role as it builds them.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
