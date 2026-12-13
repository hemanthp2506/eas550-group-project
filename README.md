# Olist e-commerce data project

[![CI](https://github.com/hemanthp2506/eas550-group-project/actions/workflows/ci.yml/badge.svg)](https://github.com/hemanthp2506/eas550-group-project/actions/workflows/ci.yml)

We take a tenth of the public Olist data, 9,901 orders from a Brazilian online marketplace,
and turn it into a PostgreSQL database that answers real business questions. A small web
dashboard sits on top.

- **Phase 1** designs a clean, normalized database and a loader that checks every row before
  it goes in and can safely be run again.
- **Phase 2** builds a star schema on top of it with dbt, adds automated tests and CI, answers
  three business questions in SQL, and looks at how PostgreSQL runs one of them.
- **Phase 3** adds a Streamlit dashboard. It answers two questions from the star schema,
  reads the data through a read-only login, and runs on Render with the database on
  Neon.

**Team:** Hemanth Poondla, Harini Karnati, Saksham Saxena

**Live dashboard:** https://olist-dashboard-kckg.onrender.com (Render's free tier: after 15
minutes without visitors, the first page takes about a minute to wake up). It also runs
locally in a few commands (see [Run it](#run-it)).

## The dashboard

<img src="docs/screenshots/01_overview.png" alt="The dashboard with its default filters" width="720">

The page answers two questions. Every number on it comes from a SQL query on PostgreSQL.

- **Filters.** The sidebar's purchase period, customer states and product categories are sent
  to the queries as bound parameters.
- **Where each number came from.** A line under each chart gives the number of rows and says
  whether they came from PostgreSQL just now or from the 10-minute cache. A panel shows the
  exact SQL, its parameters and the rows it returned.

More screenshots, including a filtered view and the empty-result message, are in
[docs/screenshots/](docs/screenshots/README.md).

**What it found**, with the default filters (purchases from Jan 2017 to Aug 2018, all states
and categories):

1. **Which product categories bring in the most revenue, month by month?**
   - The top 8 of 72 categories bring in 55% of item revenue, led by health beauty
     (R$ 118,301) and watches gifts (R$ 118,143).
   - Revenue per month in Jan–Aug 2018 was more than double that of Jan–Aug 2017.
   - November 2017, the month of Black Friday, was the strongest month (R$ 107,884).
2. **Where do deliveries take longest, and how often do they arrive late?** It depends on
   where the customer lives.
   - São Paulo gets its orders in 8.7 days on average, and 4.8% arrive late.
   - In Sergipe, Alagoas and Pará, deliveries take 22 to 27 days, and in Sergipe one order in
     five arrives late.
   - Rio de Janeiro, next door to São Paulo, is the exception: 15.4 days, and 11.3% arrive late.

[docs/dashboard.md](docs/dashboard.md) defines every measure and filter. It also covers the
caching, the messages the page can show, and more detail on these findings.

## Data source and terms

The data is the
[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce),
shared under **CC BY-NC-SA 4.0** (attribution, non-commercial, share-alike). All credit goes to
Olist, and we use it for non-commercial coursework.

- **Not in this repository.** `scripts/download_olist.sh` downloads the data and checks it
  against recorded checksums.
- **What we keep.** A fixed 10% of the orders (9,901 of 99,441), picked by a hash of the order
  ID, with their items, customers, products and sellers.
- **What we leave out.** Reviews, payments and geolocation.

Exact checksums and row counts are in [docs/source_manifest.json](docs/source_manifest.json).

## Architecture

```mermaid
flowchart LR
    csv["Olist CSV files"] --> loader["Loader<br/>check · keep 10% · validate"]
    loader --> olist[("olist schema<br/>3NF, 9 tables")]
    olist -- "dbt" --> star[("analytics schema<br/>star, 5 tables")]
    star -- "olist_app, read-only" --> app["Streamlit dashboard"]
    app --> browser(("Browser"))
```

On a laptop everything runs against PostgreSQL in Docker. In the cloud, the database is on Neon
(PostgreSQL 16, AWS US East, Ohio) and the dashboard on Render's free tier.
[docs/architecture.md](docs/architecture.md) has the full diagram, the two logins and the path
of one request.

## The two schemas

**The normalized schema (`olist`)** holds nine tables in third normal form:

- `orders`, `order_customers`, `customers`
- `order_items`, `order_lines`, `order_sellers`
- `products`, `product_categories`, `sellers`

A separate `ingest` schema records every load: its files, row counts, totals and any data
issues. See the [ER diagram](docs/erd.md), the [design note](docs/design_note.md) and
[schema.sql](sql/schema.sql).

**The star schema (`analytics`)** is built by dbt:

- `fct_order_items` has one row per item sold, with its price, freight and total.
- Four dimensions describe it: `dim_customers`, `dim_products`, `dim_sellers` and `dim_dates`.
- Eight staging views sit between the two schemas.
- 38 dbt tests check keys, relationships and business rules.

See [docs/star_schema.md](docs/star_schema.md).

## Run it

You need [Docker](https://docs.docker.com/get-docker/) and [uv](https://docs.astral.sh/uv/).

### Locally

```bash
uv sync                      # install the pinned Python packages
cp .env.example .env         # then fill in the values below
docker compose up -d         # start PostgreSQL 16
scripts/download_olist.sh    # download the Olist files and check their checksums
```

Fill in `.env`:

- For the local database: `PGHOST=localhost`, `PGPORT=5432`, `PGDATABASE=olist`,
  `PGUSER=olist`, a password of your choice in `PGPASSWORD`, and `PGSSLMODE=disable`.
- For the dashboard's own login, with a different password:
  `APP_DATABASE_URL=postgresql://olist_app:<password>@localhost:5432/olist`

Then:

```bash
uv run olist-db init                        # create the normalized schema
uv run olist-ingest                         # validate and load the 10% subset
uv run olist-db create-app-role             # create the dashboard's read-only login
uv run olist-dbt build                      # build the star schema and run its tests
uv run streamlit run app/streamlit_app.py   # then open http://localhost:8501
```

`olist-dbt build` should end with `PASS=52`. That counts 13 models, 38 tests, and one closing
step that lets the dashboard's login use the schema.

### On Neon and Render

1. Create a Neon project (PostgreSQL 16, AWS US East, Ohio). Put its direct connection string,
   and a second one for the dashboard's login, in a git-ignored `.env.neon`.
2. Run `export OLIST_ENV_FILE=.env.neon`, then the same `olist-db init`, `olist-ingest`,
   `olist-db create-app-role` and `olist-dbt build` commands as above.
3. On Render, create a Blueprint from this repository. [render.yaml](render.yaml) installs
   [requirements.txt](requirements.txt) and starts Streamlit on `$PORT` at `0.0.0.0`. The only
   secret to paste in is `APP_DATABASE_URL`.

[docs/deployment.md](docs/deployment.md) has every step, the settings, what happens on a cold
start, and a troubleshooting table.

### Tests and checks

```bash
uv run pytest                                # 86 tests: 42 for the schema and loader, 44 for the dashboard
uv run sqlfluff lint sql/                    # lint the SQL
uv run olist-query sql/reconciliation.sql    # compare counts and totals across the layers
```

The dashboard tests need the loaded database and `APP_DATABASE_URL`. Without them they are
skipped locally; in CI they fail instead.

<details>
<summary>More commands (Phases 1 and 2)</summary>

- Check counts, keys and totals after a load:
  ```bash
  uv run olist-verify --label run1 --out docs/evidence
  ```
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
- Run the Phase 2 analysis:
  ```bash
  uv run olist-dbt docs generate                 # build the documentation site
  uv run olist-query sql/analytics/*.sql         # run the three analytical queries
  uv run olist-perf --out docs/evidence/phase2   # time the seller query with and without the index
  scripts/demo_failing_test.sh                   # watch a test catch broken data (own database)
  ```
- `uv run olist-ingest --dry-run` checks the data without writing anything.
- `uv run olist-db reset --yes` deletes the loaded data and rebuilds the tables.
- `uv run olist-dbt` takes any dbt command, for example
  `uv run olist-dbt test --select fct_order_items`.

</details>

## Security

| Login | Used by | Allowed to |
|---|---|---|
| Owner (`olist` locally, Neon's owner login in the cloud) | the loader and dbt, run from a laptop or in CI | create tables, load data, build the star schema |
| `olist_app` | the dashboard only | read the five star-schema tables, and nothing else |

- **Read-only, checked twice.**
  - `olist_app` can't see the `olist` or `ingest` schemas or the staging views.
  - Its sessions are read-only, and its queries stop after 10 seconds.
  - The dashboard checks this at startup and refuses to run with a login that can do more.
- **Secrets stay out of the code.**
  - Connection strings live only in the git-ignored `.env` and `.env.neon` files and in
    Render's environment settings.
  - Render gets only `APP_DATABASE_URL`.
  - [.env.example](.env.example) lists the setting names without values.
- **Encrypted connections.** The dashboard requires TLS (`sslmode=require`) for any database
  that isn't on the same machine. Render serves the page over HTTPS.
- **No SQL built from input.**
  - The queries are fixed files.
  - Filter values are checked against the lists PostgreSQL returned.
  - The values are sent separately, as bound parameters.
- **Safe errors.** Visitors see a short message, never a stack trace or connection details;
  the details go to the server log.

## How CI works

Every push and pull request to `main` runs [the CI workflow](.github/workflows/ci.yml) against
a fresh PostgreSQL 16 that exists only for that run. It:

1. installs the locked packages and checks that `requirements.txt`, which Render uses, matches
   `uv.lock`;
2. lints the SQL with SQLFluff;
3. runs the schema and loader tests;
4. loads a small made-up dataset of 20 orders;
5. creates the dashboard's read-only login;
6. builds the dbt models and runs their 38 tests;
7. runs the dashboard tests: the queries, the read-only login and the page itself;
8. generates the dbt docs.

It never touches a real database and never downloads the Olist data.

## Limitations

- **A 10% sample.** Totals are about a tenth of the real marketplace. Small states have few
  orders, so by default the delivery chart leaves out states with fewer than 20 delivered
  orders.
- **Thin months at the edges.** Sep–Dec 2016 and Sep 2018 hold only 33 of the 9,901 orders, so
  the dashboard's default period is Jan 2017 to Aug 2018.
- **Not everything is loaded.** Reviews, payments and geolocation are left out. "Item revenue"
  means item prices without freight, not what customers actually paid.
- **"Late" is measured against Olist's own estimate.** The estimates are generous: deliveries
  were promised 24.3 days after purchase on average, and took 12.6.
- **Free hosting sleeps.** Render's free service sleeps after 15 idle minutes and takes about
  a minute to wake. Neon's free database pauses after 5 idle minutes. See
  [docs/deployment.md](docs/deployment.md#cold-starts).
- **A snapshot.** The data ends in September 2018.

## What's where

**Phase 3**

| Deliverable | Where |
|---|---|
| Dashboard page, input checks and database access | [app/](app/) |
| Dashboard SQL, run with bound parameters | [sql/dashboard/](sql/dashboard/) |
| Questions, measures, filters, caching and findings | [docs/dashboard.md](docs/dashboard.md) |
| Architecture diagram | [docs/architecture.md](docs/architecture.md) |
| Deployment, cold starts and running locally | [docs/deployment.md](docs/deployment.md), [render.yaml](render.yaml), [requirements.txt](requirements.txt) |
| Read-only login and its grants | [db.py](src/olist_pipeline/db.py) (`olist-db create-app-role`), [grant macro](dbt/macros/grant_select_to_app_role.sql) |
| Dashboard tests | [tests/dashboard/](tests/dashboard/) |
| Counts and totals reconciled across the layers | [docs/reconciliation.md](docs/reconciliation.md), [sql/reconciliation.sql](sql/reconciliation.sql) |
| Screenshots | [docs/screenshots/](docs/screenshots/README.md) |
| Checks of the hosted dashboard and the Neon database | [hosted_check.md](docs/evidence/phase3/hosted_check.md), [final_check.md](docs/evidence/phase3/final_check.md) |
| Contributions record | [docs/contributions.md](docs/contributions.md) |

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

## Tested with

Python 3.13.9, PostgreSQL 16.12, dbt-core 1.12.7 with dbt-postgres 1.11.0, Streamlit 1.68.0,
Altair 6.4.0, SQLFluff 4.5.0, pytest 9.2.0, uv 0.13.0 and Docker Compose 2.39.2. Every Python
package version is pinned in `uv.lock`. [requirements.txt](requirements.txt) pins the
dashboard's packages for Render.
