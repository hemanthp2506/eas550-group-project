# Hosted check

- **Date:** Saturday 12 December 2026, about 2:45 to 2:55 PM (EST)
- **Database:** Neon, PostgreSQL 16.16, AWS US East 2 (Ohio), reached through its direct
  (non-pooled) host with `sslmode=require`
- **Dashboard:** https://olist-dashboard-kckg.onrender.com, the free `olist-dashboard` web
  service from [render.yaml](../../../render.yaml), deployed from `main` at `8fff310`

This covers the two items the [final end-to-end check](final_check.md) left as "not checked".

## Loading Neon

The data was loaded from a laptop with `OLIST_ENV_FILE=.env.neon`, following
[docs/deployment.md](../../deployment.md).

| Command | Result |
|---|---|
| `uv run olist-db init` | Created the `olist` and `ingest` schemas. |
| `uv run olist-ingest` | Loaded the 10% subset in one run: 9,901 orders, 11,242 order items, 9,866 customers, 6,619 products, 1,617 sellers and 71 categories. No rows were rejected, and the same three seller-city corrections were made as in the local load. |
| `uv run olist-db create-app-role` | Created `olist_app`, the dashboard's login. Neon doesn't accept pre-hashed passwords, so the password went over the encrypted connection and Neon hashed it. |
| `uv run olist-dbt build` | `PASS=52 WARN=0 ERROR=0 SKIP=0 TOTAL=52` in about 10 seconds. |
| `uv run olist-query sql/reconciliation.sql` | All 14 measures match at every layer, with the same numbers as the local database: 9,901 orders, 11,242 units, R$ 1,329,141.86 in item prices and R$ 224,877.74 in freight. No fact row is without a matching dimension row. |

The first try at `create-app-role` failed. Neon takes a pre-hashed password when the statement
runs but refuses it when the transaction commits, so the fallback, which ran inside the same
transaction, never got the chance. Commit `27bd0c1` makes the second attempt in a new
transaction, and the run above used it.

## The dashboard's login on Neon

Connected with the dashboard's own connection string, as `olist_app`:

| Check | Result |
|---|---|
| `default_transaction_read_only` | `on` |
| `statement_timeout` | `10s` |
| Rows it can read | `dim_customers` 9,901, `dim_dates` 729, `dim_products` 6,619, `dim_sellers` 1,617, `fct_order_items` 11,242 |
| `SELECT` from `olist.orders` | Refused: insufficient privilege |
| `CREATE TABLE` in `analytics` | Refused: read-only transaction |
| TLS | In use on the connection |

## The dashboard on Render

| Check | Result |
|---|---|
| `GET /_stcore/health` | `200`, body `ok` |
| `GET /` | `200` over HTTPS |
| The page with its default filters | The same numbers as the local dashboard: 9,759 orders, 11,153 units, R$ 1.31M in item revenue, 12.6 days to deliver on average, 6.7% delivered late. In Q1, health beauty leads with R$ 118,301. In Q2, SE is slowest at 26.7 days and most often late at 20.0%, and SP is fastest at 8.7 days. |
| Customer states set to RJ | Every number changed, and the page said PostgreSQL was queried just then, in 12 to 14 ms: 1,293 orders, 1,489 units, R$ 179.8k, 15.4 days, 11.3% late. Watches gifts became the top category in Q1, with R$ 19,877. |

The service had just been deployed, so it was awake. A cold start after a quiet spell wasn't
timed here; [docs/deployment.md](../../deployment.md#cold-starts) explains what to expect.

## CI

`8fff310`, the commit Render deployed, passed CI:
[run 49016395925](https://github.com/hemanthp2506/eas550-group-project/actions/runs/49016395925).
