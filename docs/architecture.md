# Architecture

Data moves through four stages. We load a checked 10% subset of the Olist files into a
normalized PostgreSQL schema, and dbt builds a star schema from it. A Streamlit dashboard then
reads only the star schema, through a login that can't change anything.

```mermaid
flowchart TB
    src["Olist CSV files<br/>Kaggle · CC BY-NC-SA 4.0"]

    subgraph loader["Loader · olist-ingest (Python)"]
        chk["Check<br/>checksums"] --> sub["Keep 10% of orders<br/>by a hash of order_id"] --> val["Validate and<br/>clean rows"] --> load["Load in one transaction<br/>safe to rerun"]
    end

    subgraph db["PostgreSQL 16 · Docker on a laptop, Neon in the cloud"]
        olist[("olist schema<br/>9 tables in 3NF")]
        ingest[("ingest schema<br/>run log, data issues")]
        stg["analytics schema<br/>8 staging views"]
        star[("analytics schema<br/>fct_order_items + 4 dimensions")]
        olist --> stg --> star
    end

    dbt["dbt · olist-dbt build<br/>models and tests"]

    subgraph render["Render · free web service"]
        app["Streamlit dashboard<br/>app/streamlit_app.py"]
    end

    user(("Browser"))

    src --> loader
    loader --> olist
    loader --> ingest
    dbt -. "builds and tests" .-> stg
    star -- "olist_app login<br/>read-only · TLS · bound parameters" --> app
    app -- "HTTPS" --> user
```

## The parts

| Part | What it does | Code and docs |
|---|---|---|
| Source files | The public Olist CSV files, checked against recorded checksums before anything is loaded | [download_olist.sh](../scripts/download_olist.sh), [source_manifest.json](source_manifest.json) |
| Loader | Keeps a fixed 10% of orders, validates every row and loads all nine tables in one transaction, recording each run. A second run changes nothing | [src/olist_pipeline/](../src/olist_pipeline/) |
| Normalized schema | Nine tables in third normal form (`olist`), plus run history and data issues (`ingest`) | [schema.sql](../sql/schema.sql), [erd.md](erd.md) |
| Star schema | dbt staging views, then `fct_order_items` (one row per order item) and four dimensions, all in `analytics` | [dbt/models/](../dbt/models/), [star_schema.md](star_schema.md) |
| Dashboard | A Streamlit app. Each chart comes from a SQL file run with bound parameters | [app/](../app/), [sql/dashboard/](../sql/dashboard/) |
| Hosting | Neon runs the database (PostgreSQL 16, AWS US East, Ohio) and Render runs the dashboard (a free web service in its Ohio region) | [render.yaml](../render.yaml) |
| CI | On every push it lints the SQL, runs the Python tests, loads a 20-order made-up dataset, builds and tests the dbt models, and runs the dashboard tests, all on a throwaway database | [ci.yml](../.github/workflows/ci.yml) |

## Two logins

| Login | Used by | Allowed to |
|---|---|---|
| Owner (`olist` locally) | the loader and dbt, run from a laptop or in CI | create tables, load data, build the star schema |
| `olist_app` | the dashboard only | read the five star-schema tables, and nothing else |

The dashboard's login can't write anything. Every transaction it opens is read-only, its
queries stop after 10 seconds, and it can't see the `olist` or `ingest` schemas or the staging
views. The app checks this when it starts and refuses to run with a login that can do more.
Render only ever gets the `olist_app` connection string. The owner login stays on the laptop
that loads the data.

## One request, start to finish

1. Someone opens the dashboard's URL. If nobody has used it for 15 minutes, Render will have
   put it to sleep, and the first page takes about a minute to appear.
2. Streamlit runs [streamlit_app.py](../app/streamlit_app.py). The sidebar filters are
   checked, then passed as bound parameters to the SQL files in
   [sql/dashboard/](../sql/dashboard/).
3. The queries run on Neon as `olist_app`, over TLS. If the database is still waking up, the
   page asks you to wait a few seconds and press **Refresh data** instead of showing an error.
4. Each result is cached for 10 minutes for that combination of filters, so switching back to
   a filter you've already used is instant. **Refresh data** clears the cache.

## Same code, two places

| | On a laptop | In the cloud |
|---|---|---|
| Database | PostgreSQL 16 in Docker | Neon |
| Loading and dbt | settings from `.env` | settings from `.env.neon` (`OLIST_ENV_FILE=.env.neon`) |
| Dashboard | `uv run streamlit run app/streamlit_app.py` | Render, set up from [render.yaml](../render.yaml) |
| Dashboard login | `APP_DATABASE_URL` in `.env` | `APP_DATABASE_URL` in Render's environment settings |

Both env files are git-ignored. [.env.example](../.env.example) lists the setting names
without any values.
