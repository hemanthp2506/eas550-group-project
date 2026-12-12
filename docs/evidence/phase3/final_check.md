# Final end-to-end check

- **Date:** Friday 11 December 2026, about 10:35 PM (EST)
- **Commit checked:** `5a99fd22c525e1aea156b05751bf89d866d80011` ("Update the README for Phase 3"),
  the last commit before this record. It was committed locally but not yet pushed, and the
  working tree was clean.
- **Machine:** a laptop with PostgreSQL 16.12 in Docker. Tool versions are as listed under
  "Tested with" in the [README](../../../README.md).

## Fresh clone

The committed history was cloned into an empty folder, so nothing uncommitted could affect the
result. The git-ignored `.env` was copied in so the database tests could connect.

| Command | Result |
|---|---|
| `uv sync --frozen` | Installed the locked packages without changing `uv.lock`. |
| `uv export --only-group app --no-hashes --no-emit-project --frozen \| diff - requirements.txt` | No differences: the file Render installs matches the lock file. |
| `uv run sqlfluff lint sql/` | No violations in the 12 SQL files. |
| `uv run pytest -q` | 86 passed in 17.9 s: 42 schema and loader tests and 44 dashboard tests. |

## Local database

| Command | Result |
|---|---|
| `uv run olist-dbt build` | `PASS=52 WARN=0 ERROR=0 SKIP=0 TOTAL=52`. That covers 13 models (8 staging views and 5 star-schema tables), 38 data tests, and the closing step that lets the dashboard's login use the schema. |
| `uv run olist-query sql/reconciliation.sql` | All 14 measures match at every layer. That includes 9,901 orders, 11,242 units, R$ 1,329,141.86 in item prices and R$ 224,877.74 in freight. No fact row is without a matching dimension row. |

## Hosted dashboard and database

- **Render: not checked.** The service had not been created when this check ran, so there was
  no URL to test `/_stcore/health` or the page against.
- **Neon: not checked.** The Neon database had not been loaded yet, so `sql/reconciliation.sql`
  ran only on the local database.

The steps for both are in [docs/deployment.md](../../deployment.md). Both were checked the next
day, once the service and the database were set up: see [hosted_check.md](hosted_check.md).

## CI

- The last pushed commit, `7d0720e`, passed CI:
  [run 48900145748](https://github.com/hemanthp2506/eas550-group-project/actions/runs/48900145748).
- The commits after it, this record included, go up with the final push. Their run will
  appear in the
  [CI workflow's run list](https://github.com/hemanthp2506/eas550-group-project/actions/workflows/ci.yml).
