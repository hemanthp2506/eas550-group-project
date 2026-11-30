#!/usr/bin/env bash
# Show that a dbt test catches a deliberately invalid fixture, then restore the valid data.
#
#   scripts/demo_failing_test.sh [output-file]
#
# Runs in its own throwaway database (olist_fixture unless FIXTURE_DATABASE is set), never
# the main one:
#   1. load a copy of tests/fixtures/olist in which one order's shipping deadline is moved
#      to before the order was placed (the loader accepts it: it is a valid timestamp);
#   2. dbt build -> the business-rule test assert_shipping_deadline_not_before_purchase fails;
#   3. reload the valid fixture (the upsert puts the original deadline back) -> dbt build passes.
set -euo pipefail
cd "$(dirname "$0")/.."
export PGDATABASE="${FIXTURE_DATABASE:-olist_fixture}"
export DBT_USE_COLORS=false
invalid="$(mktemp -d)"
trap 'rm -rf "$invalid"' EXIT
cp tests/fixtures/olist/*.csv "$invalid/"

demo() {
  echo "== Throwaway database: $PGDATABASE =="
  uv run olist-db init --create-database >/dev/null 2>&1 || uv run olist-db reset --yes >/dev/null
  echo "schema ready"
  echo
  echo "== 1. Make the fixture invalid: one shipping deadline before its purchase =="
  uv run python - "$invalid" <<'PY'
import csv, sys
from pathlib import Path
folder = Path(sys.argv[1])
items_path = folder / "olist_order_items_dataset.csv"
items = list(csv.reader(items_path.open(newline="")))
order_id, seller_id, old = items[1][0], items[1][3], items[1][4]
new = "2017-12-01 00:00:00"
for row in items[1:]:
    if row[0] == order_id and row[3] == seller_id:
        row[4] = new  # every item of this order and seller, so the loader's FD check still holds
csv.writer(items_path.open("w", newline="")).writerows(items)
orders = {r[0]: r[3] for r in csv.reader((folder / "olist_orders_dataset.csv").open(newline=""))}
print(f"order {order_id}: purchased {orders[order_id]}, shipping deadline {old} -> {new}")
PY
  uv run olist-ingest --data-dir "$invalid" --allow-source-change
  echo
  echo "== 2. dbt build on the invalid fixture (a test must fail) =="
  if uv run olist-dbt build; then
    echo "UNEXPECTED: dbt build passed on invalid data"
    return 1
  fi
  echo "dbt build failed, as expected"
  echo
  echo "== 3. Restore the valid fixture and build again =="
  uv run olist-ingest --data-dir tests/fixtures/olist --allow-source-change
  uv run olist-dbt build
  echo
  echo "Valid data restored; dbt build passes."
}

if [ $# -ge 1 ]; then
  demo 2>&1 | tee "$1"
else
  demo
fi
