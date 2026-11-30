"""Compare the seller query with and without an index on the same data (repeatable).

    uv run olist-perf                                # 5 runs per version, results printed
    uv run olist-perf --out docs/evidence/phase2     # also save plans and timings

Steps: VACUUM ANALYZE the star schema, record table sizes and planner settings, then run
EXPLAIN (ANALYZE, BUFFERS) on sql/performance/seller_monthly_sales.sql several times without
the seller_id index and several times with it (sql/performance/seller_index.sql), and check
that both versions return identical rows. The index is left in place afterwards.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
from pathlib import Path

from sqlalchemy import Connection

from .config import SQL_DIR, database_url, get_engine

QUERY_SQL = SQL_DIR / "performance" / "seller_monthly_sales.sql"
INDEX_SQL = SQL_DIR / "performance" / "seller_index.sql"
TABLES = ["fct_order_items", "dim_customers", "dim_products", "dim_sellers", "dim_dates"]
SETTINGS = ["server_version", "shared_buffers", "work_mem", "effective_cache_size",
            "random_page_cost", "seq_page_cost"]


def seller_indexes(conn: Connection) -> list[str]:
    """Single-column indexes on analytics.fct_order_items(seller_id), whatever their name."""
    return list(conn.exec_driver_sql("""
        SELECT i.relname
        FROM pg_index AS x
        INNER JOIN pg_class AS i ON x.indexrelid = i.oid
        INNER JOIN pg_class AS t ON x.indrelid = t.oid
        INNER JOIN pg_attribute AS a ON a.attrelid = t.oid AND a.attnum = x.indkey[0]
        WHERE t.oid = 'analytics.fct_order_items'::regclass
          AND x.indnatts = 1 AND a.attname = 'seller_id'
    """).scalars())


def table_sizes(conn: Connection) -> list[dict]:
    rows = conn.exec_driver_sql("""
        SELECT c.relname, c.reltuples::bigint, c.relpages,
               pg_relation_size(c.oid), pg_indexes_size(c.oid), pg_total_relation_size(c.oid)
        FROM pg_class AS c
        WHERE c.relnamespace = 'analytics'::regnamespace AND c.relname = ANY(%(names)s)
        ORDER BY pg_total_relation_size(c.oid) DESC
    """, {"names": TABLES}).all()
    return [{"table": r[0], "rows": r[1], "pages": r[2], "table_bytes": r[3],
             "index_bytes": r[4], "total_bytes": r[5]} for r in rows]


def explain_runs(conn: Connection, query: str, runs: int) -> list[dict]:
    results = []
    for number in range(1, runs + 1):
        plan = "\n".join(conn.exec_driver_sql("EXPLAIN (ANALYZE, BUFFERS) " + query).scalars())
        buffers = re.search(r"Buffers: (.*)", plan)
        hit = re.search(r"shared hit=(\d+)", buffers.group(1)) if buffers else None
        read = re.search(r"read=(\d+)", buffers.group(1)) if buffers else None
        results.append({
            "run": number,
            "execution_ms": float(re.search(r"Execution Time: ([\d.]+) ms", plan).group(1)),
            "planning_ms": float(re.search(r"Planning Time: ([\d.]+) ms", plan).group(1)),
            "shared_hit": int(hit.group(1)) if hit else 0,
            "shared_read": int(read.group(1)) if read else 0,
            "plan": plan,
        })
    return results


def summary(runs: list[dict]) -> dict:
    times = [r["execution_ms"] for r in runs]
    return {"min_ms": min(times), "median_ms": statistics.median(times), "max_ms": max(times)}


def kib(n: int) -> str:
    return f"{n / 1024:,.0f} kB"


def render(sizes, settings, versions, same, runs) -> str:
    lines = ["# Performance runs: seller query without and with an index", "",
             f"Query: `sql/performance/seller_monthly_sales.sql`. Index: "
             f"`sql/performance/seller_index.sql`. {runs} EXPLAIN (ANALYZE, BUFFERS) runs per "
             "version, one after the other, after VACUUM ANALYZE on the same database.", "",
             "## Environment", "", "| setting | value |", "|---|---|"]
    lines += [f"| {name} | {value} |" for name, value in settings.items()]
    lines += ["", "## Table sizes (after VACUUM ANALYZE, with the index)", "",
              "| table | rows | pages (8 kB) | table | indexes | total |", "|---|---:|---:|---:|---:|---:|"]
    lines += [f"| {s['table']} | {s['rows']:,} | {s['pages']:,} | {kib(s['table_bytes'])} | "
              f"{kib(s['index_bytes'])} | {kib(s['total_bytes'])} |" for s in sizes]
    for label, data in versions.items():
        lines += ["", f"## {label}", "", "| run | execution (ms) | planning (ms) | shared hit | shared read |",
                  "|---:|---:|---:|---:|---:|"]
        lines += [f"| {r['run']} | {r['execution_ms']:.3f} | {r['planning_ms']:.3f} | {r['shared_hit']} | "
                  f"{r['shared_read']} |" for r in data["runs"]]
        s = data["summary"]
        lines += ["", f"Execution time: min {s['min_ms']:.3f} ms, median {s['median_ms']:.3f} ms, "
                      f"max {s['max_ms']:.3f} ms. Rows returned: {data['rows']}."]
    lines += ["", f"## Same results in both versions: {'yes' if same else 'NO'}"]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="olist-perf", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=int, default=5, help="EXPLAIN ANALYZE runs per version (>= 3)")
    parser.add_argument("--out", type=Path, help="folder to save plans, timings and the summary")
    args = parser.parse_args(argv)
    if args.runs < 3:
        parser.error("use at least 3 runs per version")

    query = QUERY_SQL.read_text(encoding="utf-8").strip().rstrip(";")
    url = database_url()
    engine = get_engine(isolation_level="AUTOCOMMIT")
    versions = {}
    try:
        with engine.connect() as conn:
            settings = {name: conn.exec_driver_sql(f"SHOW {name}").scalar_one() for name in SETTINGS}
            for name in seller_indexes(conn):
                conn.exec_driver_sql(f'DROP INDEX analytics."{name}"')
            # VACUUM trims empty pages left at the end of freshly built tables (a bulk load can
            # extend a table by several pages at once); ANALYZE refreshes the planner statistics.
            conn.exec_driver_sql("VACUUM ANALYZE " + ", ".join(f"analytics.{t}" for t in TABLES))
            before = conn.exec_driver_sql(query).all()
            versions["Without index"] = {"runs": explain_runs(conn, query, args.runs), "rows": len(before)}

            conn.exec_driver_sql(INDEX_SQL.read_text(encoding="utf-8"))
            conn.exec_driver_sql("ANALYZE analytics.fct_order_items")
            after = conn.exec_driver_sql(query).all()
            versions["With index"] = {"runs": explain_runs(conn, query, args.runs), "rows": len(after)}
            sizes = table_sizes(conn)
    finally:
        engine.dispose()

    for data in versions.values():
        data["summary"] = summary(data["runs"])
    same = before == after
    report = render(sizes, settings, versions, same, args.runs)
    print(report)
    print("\n## Plan without index (last run)\n\n" + versions["Without index"]["runs"][-1]["plan"])
    print("\n## Plan with index (last run)\n\n" + versions["With index"]["runs"][-1]["plan"])

    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "performance_runs.md").write_text(report + "\n", encoding="utf-8")
        for label, file in (("Without index", "plan_without_index.txt"), ("With index", "plan_with_index.txt")):
            runs = versions[label]["runs"]
            text = (f"-- {label}: first run (right after ANALYZE)\n{runs[0]['plan']}\n\n"
                    f"-- {label}: last run (run {runs[-1]['run']})\n{runs[-1]['plan']}\n")
            (args.out / file).write_text(text, encoding="utf-8")
        raw = {"database": f"{url.host}:{url.port}/{url.database}", "settings": settings, "sizes": sizes,
               "same_results": same,
               "versions": {k: {"summary": v["summary"], "rows": v["rows"],
                                "runs": [{key: r[key] for key in r if key != "plan"} for r in v["runs"]]}
                            for k, v in versions.items()}}
        (args.out / "performance_runs.json").write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
        print(f"\nwrote performance_runs.md, performance_runs.json and two plan files to {args.out}")
    return 0 if same else 1


if __name__ == "__main__":
    raise SystemExit(main())
