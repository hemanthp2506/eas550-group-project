"""Run analytical SQL files and print the results as Markdown tables.

    uv run olist-query sql/analytics/*.sql
    uv run olist-query sql/analytics/*.sql --out docs/evidence/phase2/query_results.md

The queries read the dbt star schema (schema analytics), so run `uv run olist-dbt build` first.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .config import PROJECT_ROOT, database_url, describe, get_engine


def to_markdown(columns: list[str], rows: list[tuple]) -> str:
    lines = ["| " + " | ".join(columns) + " |", "|" + "|".join("---" for _ in columns) + "|"]
    for row in rows:
        lines.append("| " + " | ".join("" if value is None else str(value) for value in row) + " |")
    return "\n".join(lines)


def title_of(sql: str, path: Path) -> str:
    """The first comment line of the file, e.g. '-- Q1. Which ...' -> 'Q1. Which ...'."""
    for line in sql.splitlines():
        if line.startswith("--"):
            return line.lstrip("- ").strip()
    return path.stem


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="olist-query", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="+", type=Path, help="SQL files to run, in order")
    parser.add_argument("--out", type=Path, help="also write the results to this Markdown file")
    args = parser.parse_args(argv)

    url = database_url()
    sections = []
    engine = get_engine()
    try:
        with engine.connect() as conn:
            for path in args.files:
                sql = path.read_text(encoding="utf-8")
                result = conn.exec_driver_sql(sql)
                columns, rows = list(result.keys()), result.fetchall()
                shown = path.resolve().relative_to(PROJECT_ROOT) if path.resolve().is_relative_to(
                    PROJECT_ROOT) else path
                sections.append(f"## {title_of(sql, path)}\n\nSQL: `{shown}` ({len(rows)} rows)\n\n"
                                + to_markdown(columns, rows))
    finally:
        engine.dispose()

    report = (f"# Analytical query results\n\nDatabase: `{url.host}:{url.port}/{url.database}`\n\n"
              + "\n\n".join(sections))
    print(report)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report + "\n", encoding="utf-8")
    print(f"\n(connected to {describe(url)})" if not args.out else f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
