# Contributions

Who did what in each phase, with links to the commits and files. Team: Hemanth Poondla,
Harini Karnati and Saksham Saxena.

## At a glance

- **Hemanth Poondla:**
  - Phase 1: project setup, the source data, the ERD and the design note.
  - Phase 2: the dbt setup, the fact table, the business-rule tests and the index
    comparison.
  - Phase 3: the dashboard's database connection and its tests, the architecture diagram, the
    screenshots and the hosted check.
- **Harini Karnati:**
  - Phase 1: the normalized schema and its verification queries.
  - Phase 2: the dbt staging views, the key and relationship tests, the failing-test demo and
    the write-up of the analytical queries.
  - Phase 3: the dashboard's queries, the deployment doc and the final end-to-end check.
- **Saksham Saxena:**
  - Phase 1: the loader and the verification runner.
  - Phase 2: CI, the four dimensions, the analytical queries and the performance runs.
  - Phase 3: the read-only role, the Streamlit app, the Render deployment and the
    reconciliation.

## Phase 1: relational model and ingestion (Nov 11–15)

Phase 1 went in through
[pull request #1](https://github.com/hemanthp2506/eas550-group-project/pull/1), merged on
15 November.

| Member | Work | Commit |
|---|---|---|
| Hemanth | Project setup ([pyproject.toml](../pyproject.toml), [docker-compose.yml](../docker-compose.yml)), the data download ([download_olist.sh](../scripts/download_olist.sh)) and the [source manifest](source_manifest.json); the [ERD](erd.md) and the [design note](design_note.md); evidence from full run 2 ([load](evidence/ingest_run2.txt), [checks](evidence/verify_run2.md)) | [ab1d638](https://github.com/hemanthp2506/eas550-group-project/commit/ab1d638) |
| Harini | The normalized schema ([schema.sql](../sql/schema.sql)), the verification queries ([verify.sql](../sql/verify.sql)), the database commands ([db.py](../src/olist_pipeline/db.py)) and the [schema tests](../tests/test_schema.py); evidence from full run 1 ([load](evidence/ingest_run1.txt), [checks](evidence/verify_run1.md)) | [737a9ab](https://github.com/hemanthp2506/eas550-group-project/commit/737a9ab) |
| Saksham | The loader, with the subset rule, validation and safe reruns ([src/olist_pipeline/](../src/olist_pipeline/)); the verification runner ([verify.py](../src/olist_pipeline/verify.py)) and the [ingestion tests](../tests/test_ingest.py); evidence from the 200-order trial run ([load](evidence/ingest_slice.txt), [checks](evidence/verify_slice.md)) | [aa7c0d1](https://github.com/hemanthp2506/eas550-group-project/commit/aa7c0d1) |

## Phase 2: star schema, tests, CI and SQL (Nov 28 – Dec 1)

| Member | Work | Commits |
|---|---|---|
| Hemanth | dbt Core and the `olist-dbt` command ([dbt_project.yml](../dbt/dbt_project.yml)); the fact table ([fct_order_items.sql](../dbt/models/marts/fct_order_items.sql)); the business-rule and row-count tests ([dbt/tests/](../dbt/tests/)); the index comparison and the `olist-perf` command ([sql/performance/](../sql/performance/)); the [performance note](performance_note.md); a shorter README | [9782215](https://github.com/hemanthp2506/eas550-group-project/commit/9782215), [7e8c1ea](https://github.com/hemanthp2506/eas550-group-project/commit/7e8c1ea), [f26184d](https://github.com/hemanthp2506/eas550-group-project/commit/f26184d), [85d5726](https://github.com/hemanthp2506/eas550-group-project/commit/85d5726), [52d692e](https://github.com/hemanthp2506/eas550-group-project/commit/52d692e), [a4a6930](https://github.com/hemanthp2506/eas550-group-project/commit/a4a6930) |
| Harini | The dbt sources and staging views ([dbt/models/staging/](../dbt/models/staging/)); the mart documentation, with the key and relationship tests ([_marts.yml](../dbt/models/marts/_marts.yml)); the failing-test demo ([script](../scripts/demo_failing_test.sh), [output](evidence/phase2/dbt_test_failure.txt)); the write-up of the analytical queries ([analytical_queries.md](analytical_queries.md), [results](evidence/phase2/query_results.md)); the Phase 2 README | [3111663](https://github.com/hemanthp2506/eas550-group-project/commit/3111663), [ef12471](https://github.com/hemanthp2506/eas550-group-project/commit/ef12471), [e3cb665](https://github.com/hemanthp2506/eas550-group-project/commit/e3cb665), [008058d](https://github.com/hemanthp2506/eas550-group-project/commit/008058d), [c8e34f1](https://github.com/hemanthp2506/eas550-group-project/commit/c8e34f1) |
| Saksham | CI and its synthetic fixture ([ci.yml](../.github/workflows/ci.yml), [fixture](../tests/fixtures/olist/)); the customer, product, seller and date dimensions ([dbt/models/marts/](../dbt/models/marts/)); the three analytical queries and the `olist-query` command ([sql/analytics/](../sql/analytics/)); the [star schema doc](star_schema.md) and the [full build results](evidence/phase2/dbt_build_full.txt); the performance runs and keeping the index ([runs](evidence/phase2/performance_runs.md)) | [995fc33](https://github.com/hemanthp2506/eas550-group-project/commit/995fc33), [2635829](https://github.com/hemanthp2506/eas550-group-project/commit/2635829), [ff45967](https://github.com/hemanthp2506/eas550-group-project/commit/ff45967), [f95c3db](https://github.com/hemanthp2506/eas550-group-project/commit/f95c3db), [5b07b22](https://github.com/hemanthp2506/eas550-group-project/commit/5b07b22) |

## Phase 3: dashboard, deployment and final checks (Dec 9–12)

| Member | Work | Commits |
|---|---|---|
| Hemanth | The dashboard's database connection ([app/db.py](../app/db.py)); the tests for the dashboard and its read-only login ([tests/dashboard/](../tests/dashboard/)); the [architecture diagram](architecture.md); the [screenshots](screenshots/README.md); the Phase 3 README; the live link and the [hosted check](evidence/phase3/hosted_check.md) | [9531c80](https://github.com/hemanthp2506/eas550-group-project/commit/9531c80), [7ca7d6a](https://github.com/hemanthp2506/eas550-group-project/commit/7ca7d6a), [3c4c215](https://github.com/hemanthp2506/eas550-group-project/commit/3c4c215), [08796fa](https://github.com/hemanthp2506/eas550-group-project/commit/08796fa), [5a99fd2](https://github.com/hemanthp2506/eas550-group-project/commit/5a99fd2), [a6b89b4](https://github.com/hemanthp2506/eas550-group-project/commit/a6b89b4) |
| Harini | The dashboard's queries, with bound parameters and input checks ([app/queries.py](../app/queries.py), [sql/dashboard/](../sql/dashboard/)); running the dashboard tests in CI; the [deployment doc](deployment.md), covering cold starts and running locally; the [final end-to-end check](evidence/phase3/final_check.md); this record | [a70102b](https://github.com/hemanthp2506/eas550-group-project/commit/a70102b), [ce9c712](https://github.com/hemanthp2506/eas550-group-project/commit/ce9c712), [ba0539e](https://github.com/hemanthp2506/eas550-group-project/commit/ba0539e), [8fff310](https://github.com/hemanthp2506/eas550-group-project/commit/8fff310) |
| Saksham | The read-only database role ([grant macro](../dbt/macros/grant_select_to_app_role.sql)); the Streamlit app ([streamlit_app.py](../app/streamlit_app.py)); the Render settings and pinned requirements ([render.yaml](../render.yaml), [requirements.txt](../requirements.txt)); the [reconciliation](reconciliation.md) of counts and totals across the layers; the [dashboard doc](dashboard.md); the fix for setting up the dashboard's login on Neon | [a09af0b](https://github.com/hemanthp2506/eas550-group-project/commit/a09af0b), [888505c](https://github.com/hemanthp2506/eas550-group-project/commit/888505c), [7d0720e](https://github.com/hemanthp2506/eas550-group-project/commit/7d0720e), [562c140](https://github.com/hemanthp2506/eas550-group-project/commit/562c140), [718a45b](https://github.com/hemanthp2506/eas550-group-project/commit/718a45b), [27bd0c1](https://github.com/hemanthp2506/eas550-group-project/commit/27bd0c1) |

## Checking each other's work

Phase 1 went in through a pull request. Phases 2 and 3 were committed straight to `main`, with
CI running on every push. In each phase, one member also checked another member's work:

- **Phase 1:**
  - Harini's full run 1 and Hemanth's full run 2 tested Saksham's loader.
  - The second run, on the same files, changed nothing
    ([verify_run2.md](evidence/verify_run2.md)).
- **Phase 2:**
  - Harini's failing-test demo showed that Hemanth's business-rule test catches bad data
    ([dbt_test_failure.txt](evidence/phase2/dbt_test_failure.txt)).
  - Saksham re-ran Hemanth's index comparison, five runs per version, and kept the index in
    the fact table ([performance_runs.md](evidence/phase2/performance_runs.md)).
- **Phase 3:**
  - Hemanth's dashboard tests cover Harini's queries and Saksham's read-only role
    ([tests/dashboard/](../tests/dashboard/)).
  - Harini's final check re-ran the documented commands from a fresh clone
    ([final_check.md](evidence/phase3/final_check.md)).
  - Hemanth's hosted check tested Saksham's deployment and the read-only login on Neon
    ([hosted_check.md](evidence/phase3/hosted_check.md)).
