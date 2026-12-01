# Performance note: one query, with and without an index

**Query:** monthly sales for one seller
([`sql/performance/seller_monthly_sales.sql`](../sql/performance/seller_monthly_sales.sql)):
the fact table filtered to one `seller_id`, joined to `dim_dates`, grouped by month. This is
the lookup a seller page in the application will run, once per page view. We picked it on
purpose: our three analytical queries read most of the fact table, so for them a sequential
scan is already the right plan and an index can't help. A single-seller lookup is selective,
which is where an index can matter.

**Index compared:** a B-tree on `fct_order_items (seller_id)`
([`sql/performance/seller_index.sql`](../sql/performance/seller_index.sql)).

**Setup:** local PostgreSQL 16.12 in Docker, our 9,901-order subset, default settings
(`shared_buffers` 128 MB, `work_mem` 4 MB, `random_page_cost` 4). `uv run olist-perf` runs
`VACUUM ANALYZE` on the star schema, then five `EXPLAIN (ANALYZE, BUFFERS)` runs without the
index, creates the index, runs `ANALYZE` again and does five more runs. Both versions run on
the same data in the same session. Plans: [without index](evidence/phase2/plan_without_index.txt),
[with index](evidence/phase2/plan_with_index.txt); all numbers:
[performance_runs.md](evidence/phase2/performance_runs.md).

## Table sizes

| table | rows | pages (8 kB) | size |
|---|---:|---:|---:|
| fct_order_items | 11,242 | 388 | 3.0 MB (+ 184 kB index) |
| dim_customers | 9,901 | 145 | 1.1 MB |
| dim_products | 6,619 | 99 | 792 kB |
| dim_sellers | 1,617 | 17 | 136 kB |
| dim_dates | 729 | 7 | 56 kB |

## What the plans show

**Without the index** PostgreSQL reads the whole fact table with a **sequential scan**:
388 pages, 11,242 rows, of which the filter throws away 11,032 and keeps 210. It builds a
hash table from `dim_dates` (729 rows, 7 pages), **hash-joins** the 210 rows to it, sorts them
by month and order (for `count(DISTINCT order_id)`), and aggregates them into 20 months.
The planner estimated 210 rows from the scan and got exactly 210, because `ANALYZE` had just
recorded how often each seller appears. Its only miss is the number of months: 25 estimated,
20 actual, which doesn't change the plan.

**With the index** the scan changes and everything above it stays the same. A **bitmap index
scan** reads 2 index pages to find the 210 matching rows, then a **bitmap heap scan** visits
only the 149 table pages that hold them, each page once and in physical order. That's why it
is a bitmap scan rather than a plain index scan: the 210 rows are spread over 149 of the 388
pages, and visiting them in page order avoids jumping back and forth. Estimates are again
exact (210 vs 210), and the planner's cost drops from 566 to 385, so it picks the index on
its own. Pages touched go from 395 to 158.

## Timings (execution time from EXPLAIN ANALYZE, five runs each)

| version | run 1 | run 2 | run 3 | run 4 | run 5 | median |
|---|---:|---:|---:|---:|---:|---:|
| without index | 0.823 | 0.846 | 0.756 | 0.742 | 0.817 | **0.817 ms** |
| with index | 0.306 | 0.313 | 0.342 | 0.332 | 0.339 | **0.332 ms** |

Both versions return the same 20 rows (the script compares them), and the index version is
about 2.5 times faster, saving roughly half a millisecond per lookup.

## Caching and small-data limits

- **Everything was already in memory.** Every run shows only `shared hit` buffers and no
  reads: the whole database (32 MB, of which the star schema is 5.8 MB) fits easily in the
  128 MB of `shared_buffers`, so
  these timings measure CPU work on cached pages, not disk access. On a cold cache, right
  after a restart, the first run would read from the operating system cache or the disk, and
  that would cost the sequential scan (388 pages) more than the index (151 pages).
- **The numbers are tiny.** Both versions finish in under a millisecond, where run-to-run
  noise of 10% is normal and `EXPLAIN ANALYZE` itself adds timing overhead. The ratio matters
  more than the absolute values: the sequential scan grows with the whole table (the full
  Olist data is about ten times larger), while the index lookup grows only with one seller's
  rows.
- **The index is not always the right plan.** For a seller whose rows sit on almost every page,
  or for queries like Q1–Q3 that read most of the table, a sequential scan is cheaper and the
  planner will choose it. On a table this small, a sequential scan is often the correct plan.
- **Freshly built tables can carry empty pages.** Once, right after `dbt build`, the fact
  table read 448 pages instead of 388: PostgreSQL can extend a table by several pages at once
  during a bulk load, and the unused ones stay until `VACUUM` trims them. That is why the
  script runs `VACUUM ANALYZE` first, which makes repeated runs comparable.

## Decision

We keep the index. It costs 184 kB and a little extra time when dbt rebuilds the fact table,
and it makes the per-seller lookup that the application will repeat touch 60% fewer pages.
It is declared in the model's config (`fct_order_items.sql`), so every `dbt build` recreates
it.

## Reproduce

```bash
uv run olist-dbt build
uv run olist-perf --out docs/evidence/phase2
```
