# Deployment

The dashboard runs on Render's free tier and reads from a Neon database. The same code also
runs on one laptop with Docker. [architecture.md](architecture.md) shows how the pieces fit
together.

## 1. The database on Neon

1. Create a Neon project with PostgreSQL 16 in the AWS US East (Ohio) region
   (`aws-us-east-2`), close to the Render service.
2. Under **Connect**, turn **Connection pooling** off and copy the direct connection string.
   Its host has no `-pooler` in it. The dashboard sets read-only mode and a 10-second timeout
   when it connects, and Neon's pooler doesn't keep session settings like those.
3. Create `.env.neon` in the project folder. It is git-ignored, like `.env`:

   ```bash
   DATABASE_URL=postgresql://<owner>:<password>@<host>/<database>?sslmode=require
   APP_DATABASE_URL=postgresql://olist_app:<another password>@<host>/<database>?sslmode=require
   ```

   The first line is the owner login Neon gives you. The second is the dashboard's own login.
   Give it a long random password, for example from
   `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`. Neon refuses weak
   passwords: it needs at least 60 bits of entropy.
4. Load the data and build the star schema, reading `.env.neon` instead of `.env`:

   ```bash
   scripts/download_olist.sh           # once, if the data isn't downloaded yet
   export OLIST_ENV_FILE=.env.neon
   uv run olist-db init                # create the olist and ingest schemas
   uv run olist-ingest                 # validate and load the 10% subset
   uv run olist-db create-app-role     # create olist_app: read-only, 10 s statement timeout
   uv run olist-dbt build              # build and test the star schema, granting SELECT to olist_app
   unset OLIST_ENV_FILE
   ```

   `create-app-role` lets `olist_app` read the five star-schema tables and nothing else. On
   Neon it also prints that the host doesn't accept pre-hashed passwords. That's expected:
   the password travels over the encrypted connection and Neon hashes it.

## 2. The dashboard on Render

1. In Render, choose **New → Blueprint**, connect GitHub, and pick this repository. Render
   reads [render.yaml](../render.yaml):

   | Setting | Value |
   |---|---|
   | Service | `olist-dashboard`, a free web service in the Ohio region, deployed from `main` |
   | Python | 3.13.9 (`PYTHON_VERSION`) |
   | Build | `pip install -r requirements.txt`: only the dashboard's packages, pinned to match `uv.lock` |
   | Start | `streamlit run app/streamlit_app.py --server.port $PORT --server.address 0.0.0.0` |
   | Health check | `/_stcore/health` |

2. Render asks for `APP_DATABASE_URL`. Paste the value from `.env.neon`. Because
   `render.yaml` marks it `sync: false`, it is stored only in Render, never in the repository.
3. Deploy. Once the health check passes, the dashboard is live at the service's
   `onrender.com` address. By default, Render redeploys whenever `main` changes.

## Settings

| Name | Used by | Where it lives |
|---|---|---|
| `DATABASE_URL`, or the `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD` and `PGSSLMODE` variables | the loader, dbt and `olist-db` (the owner login) | `.env` or `.env.neon` on the laptop that loads the data |
| `APP_DATABASE_URL` | the dashboard; `olist-db create-app-role` reads it to create the role | the same files, and Render's environment settings |
| `OLIST_ENV_FILE` | every command: which settings file to read instead of `.env` | the shell, only while working on Neon |
| `PYTHON_VERSION` | Render's build | `render.yaml` (not a secret) |
| `PORT` | the start command | set by Render |

Both settings files are git-ignored, and [.env.example](../.env.example) lists the names with
no values. Render never sees the owner login.

## Cold starts

Both free tiers pause when nobody is using them:

- **Render** stops a free web service after 15 minutes without traffic. The next visit starts
  it again, which takes about a minute, so the first page after a quiet spell is slow and the
  rest are quick. Cached results live in the app's memory, so the cache starts empty after a
  restart.
- **Neon** suspends a free project's database after 5 minutes of inactivity. The next query
  wakes it, which Neon says takes a few hundred milliseconds.

If a query can't reach the database, the page doesn't show an error trace. It says the database
may be waking up and asks you to wait a few seconds and press **Refresh data**. The app also
tests each connection before using it and replaces connections after five minutes, so
connections that a sleeping database dropped are renewed quietly.

## Running everything locally

Without Neon or Render, the same code runs against the Docker database. Set up `.env` as in the
[README](../README.md), then:

```bash
docker compose up -d
scripts/download_olist.sh
uv run olist-db init
uv run olist-ingest
uv run olist-dbt build
```

Add the dashboard's login to `.env`, for example
`APP_DATABASE_URL=postgresql://olist_app:<a long random password>@localhost:5432/olist`. No
`sslmode` is needed for a database on the same machine. Then:

```bash
uv run olist-db create-app-role
uv run streamlit run app/streamlit_app.py
```

and open http://localhost:8501.

## Troubleshooting

| What you see | What to check |
|---|---|
| "The dashboard is not configured yet: APP_DATABASE_URL is not set." | Add `APP_DATABASE_URL` in Render's environment settings, or in `.env` locally. |
| "The dashboard's database login can do more than read the star schema." | `APP_DATABASE_URL` points at the owner login. Use `olist_app`. |
| "The database could not be reached..." and Refresh doesn't help | The host, password and `sslmode=require` in `APP_DATABASE_URL`. Use the direct Neon host, without `-pooler`. |
| "The query could not be completed." on every chart | The star schema may not be built on Neon yet. Run `uv run olist-dbt build` with `OLIST_ENV_FILE=.env.neon`. |
| `create-app-role` fails on Neon with a password error | The password is too weak for Neon. Generate one as shown above. |
| The Render deploy fails its health check | The start command must keep `--server.port $PORT --server.address 0.0.0.0`. |
