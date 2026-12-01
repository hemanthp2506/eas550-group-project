# Olist e-commerce data project

[![CI](https://github.com/hemanthp2506/eas550-group-project/actions/workflows/ci.yml/badge.svg)](https://github.com/hemanthp2506/eas550-group-project/actions/workflows/ci.yml)

We take a tenth of the public Olist data (about 10,000 orders from a Brazilian online
marketplace) and turn it into a PostgreSQL database that can answer real business questions.

- **Phase 1** designs a clean, normalized database and a loader that checks every row before
  it goes in and can safely be run again.
- **Phase 2** builds a star schema on top of it with dbt, adds automated tests and CI, answers
  three business questions in SQL, and looks at how PostgreSQL runs one of them.

**Team:** Hemanth Poondla, Harini Karnati, Saksham Saxena

## Highlights

- **All 51 dbt checks pass**, on the full subset and on the small CI dataset.
- **The tests catch bad data.** Moving one shipping deadline to before its order makes the
  build fail; putting the right value back makes it pass again.
- **What the queries found:** the top product category usually brings in only 9–15% of a
  month's revenue; for some sellers, shipping nearly doubles what customers pay; deliveries
  take 8.8 days in São Paulo but around 20 in the Northeast.
- **An index on `seller_id`** makes a single-seller lookup about 2.5 times faster
  (0.82 ms down to 0.33 ms) and returns the same results.
- **Loading is safe to repeat.** A second run changes nothing, price and freight totals match
  the source to the cent, and no rows were rejected.
- **Small footprint:** the whole database is 32 MB, well under the 300 MB budget.

## What's where

**Phase 2**

| Deliverable | Where |
|---|---|
| Star schema: diagram, grain, measures, join paths | [docs/star_schema.md](docs/star_schema.md) |
| dbt models: 8 staging views, a fact table, 4 dimensions | [dbt/models/](dbt/models/) |
| 38 tests and the model descriptions | [dbt/tests/](dbt/tests/), [_staging.yml](dbt/models/staging/_staging.yml), [_marts.yml](dbt/models/marts/_marts.yml) |
| Test results | [dbt_build_full.txt](docs/evidence/phase2/dbt_build_full.txt) |
| A test catching deliberately broken data | [script](scripts/demo_failing_test.sh), [output](docs/evidence/phase2/dbt_test_failure.txt) |
| CI workflow and its small test dataset | [ci.yml](.github/workflows/ci.yml), [tests/fixtures/olist/](tests/fixtures/olist/) |
| Three analytical queries | [sql/analytics/](sql/analytics/), [write-up](docs/analytical_queries.md) |
| Performance note, plans and timings | [docs/performance_note.md](docs/performance_note.md), [sql/performance/](sql/performance/), [docs/evidence/phase2/](docs/evidence/phase2/) |

**Phase 1**

| Deliverable | Where |
|---|---|
| ER diagram | [docs/erd.md](docs/erd.md) |
| Design note | [docs/design_note.md](docs/design_note.md) |
| Schema | [sql/schema.sql](sql/schema.sql) |
| Loader: subset rule, validation, safe reruns | [src/olist_pipeline/](src/olist_pipeline/) |
| Verification queries | [sql/verify.sql](sql/verify.sql) |
| Schema and loader tests | [tests/](tests/) |
| Evidence from the slice, run 1 and run 2 | [docs/evidence/](docs/evidence/) |
| Source details: checksums, subset rule, row counts | [docs/source_manifest.json](docs/source_manifest.json) |

## Getting started

You need [Docker](https://docs.docker.com/get-docker/) and [uv](https://docs.astral.sh/uv/).

```bash
uv sync                      # install the pinned Python packages
cp .env.example .env         # then fill in the connection values
docker compose up -d         # start a local PostgreSQL
scripts/download_olist.sh    # download the Olist data and check its checksum
```

For the local database, `.env` needs `PGHOST=localhost`, `PGPORT=5432`, `PGDATABASE=olist`,
`PGUSER=olist`, a password of your choice in `PGPASSWORD`, and `PGSSLMODE=disable`. For a
hosted database such as Neon, set `DATABASE_URL` instead.

**Phase 1: create the database and load the data**

```bash
uv run olist-db init                                  # create the tables
uv run olist-ingest                                   # validate and load the data
uv run olist-verify --label run1 --out docs/evidence  # check counts, keys and totals
```

**Phase 2: build the star schema and run the analysis**

```bash
uv run olist-dbt build                         # build the models and run all 38 tests
uv run olist-dbt docs generate                 # build the documentation site
uv run olist-query sql/analytics/*.sql         # run the three analytical queries
uv run olist-perf --out docs/evidence/phase2   # time the seller query with and without the index
scripts/demo_failing_test.sh                   # watch a test catch broken data (own database)
```

**Checks**

```bash
uv run pytest                # schema and loader tests
uv run sqlfluff lint sql/    # lint the SQL
```

<details>
<summary>More commands</summary>

- Try the loader on a small slice first, in a separate database:
  ```bash
  PGDATABASE=olist_slice uv run olist-db init --create-database
  PGDATABASE=olist_slice uv run olist-ingest --max-orders 200
  PGDATABASE=olist_slice uv run olist-verify --label slice --out docs/evidence
  ```
- Load a second time and confirm that nothing changed:
  ```bash
  uv run olist-ingest
  uv run olist-verify --label run2 --out docs/evidence --compare run1
  ```
- `uv run olist-ingest --dry-run` checks the data without writing anything.
- `uv run olist-db reset --yes` deletes the loaded data and rebuilds the tables.
- `psql -v ON_ERROR_STOP=1 --single-transaction -f sql/schema.sql` does the same as
  `olist-db init`.
- `uv run olist-dbt` takes any dbt command, for example
  `uv run olist-dbt test --select fct_order_items`.

</details>

## How CI works

Every push and pull request to `main` runs [the CI workflow](.github/workflows/ci.yml). It
starts a fresh PostgreSQL just for that run, lints the SQL with SQLFluff, runs the Python
tests, loads a small made-up dataset (20 orders), then builds the dbt models, runs every test
and generates the docs. It never touches a real database and never downloads the Olist data.

## Data source

The data is the
[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce),
shared under **CC BY-NC-SA 4.0**; all credit goes to Olist. The data isn't included in this
repository: `scripts/download_olist.sh` downloads it and checks its checksum. We keep a fixed
10% of the orders, picked by a hash of the order ID, together with their items, customers,
products and sellers. Reviews, payments and geolocation are left out for now. Exact checksums
and row counts are in [docs/source_manifest.json](docs/source_manifest.json).

## Tested with

Python 3.13.9, PostgreSQL 16.12, dbt-core 1.12.7 with dbt-postgres 1.11.0, SQLFluff 4.5.0,
pytest 9.2.0, uv 0.13.0 and Docker Compose 2.39.2. Every Python package version is pinned in
`uv.lock`.
