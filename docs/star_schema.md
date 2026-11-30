# Analytical model: the star schema (Phase 2)

The dbt project in [`dbt/`](../dbt/) turns the normalized Phase 1 tables (schema `olist`)
into a star schema in schema `analytics`. The Phase 1 tables are good for loading data
correctly; the star schema is meant for answering questions quickly and safely.

## The star

```mermaid
erDiagram
    dim_customers ||--o{ fct_order_items : "bought (customer record of the order)"
    dim_products ||--o{ fct_order_items : "sold as"
    dim_sellers ||--o{ fct_order_items : "sold by"
    dim_dates ||--o{ fct_order_items : "purchase_date"

    fct_order_items {
        text order_item_key PK "order_id-order_item_id"
        text order_id "degenerate dimension"
        int order_item_id "1..n within the order"
        text product_id FK
        text seller_id FK
        text customer_id FK
        date purchase_date FK
        text order_status
        timestamp purchased_at
        timestamp delivered_at
        date estimated_delivery_date
        timestamp shipping_deadline_at
        numeric item_price "measure"
        numeric freight_value "measure"
        numeric item_total "measure"
    }
    dim_products {
        text product_id PK
        text category "English name, else Portuguese key, else uncategorized"
        text category_name
        text category_name_english
        int weight_g
    }
    dim_sellers {
        text seller_id PK
        text city
        text state
    }
    dim_customers {
        text customer_id PK "one per order"
        text customer_unique_id "the person"
        text city
        text state
    }
    dim_dates {
        date date_day PK
        int year
        int month
        text year_month
        int day_of_week
        boolean is_weekend
    }
```

**Fact grain:** one row of `fct_order_items` is one order item, keyed by
(order_id, order_item_id), which in Olist means **one unit sold**. Three units of the same
product are three rows.

**Measures:** `item_price`, `freight_value` and `item_total` (price + freight), in BRL per
unit. All three are additive, so summing them over any set of rows is correct.

**Join paths:** every dimension joins the fact on a single key, many-to-one:

| From the fact | To | On |
|---|---|---|
| `fct_order_items.product_id` | `dim_products` | `product_id` |
| `fct_order_items.seller_id` | `dim_sellers` | `seller_id` |
| `fct_order_items.customer_id` | `dim_customers` | `customer_id` |
| `fct_order_items.purchase_date` | `dim_dates` | `date_day` |

`order_id` and `order_status` stay on the fact as degenerate dimensions; there is no separate
order table to join.

## How the fact is built, and why nothing is double counted

The fact starts from `stg_order_items` (one row per unit) and adds the price, freight and
seller from `stg_order_lines`, the shipping deadline from `stg_order_sellers`, and the order's
customer, status and dates from `stg_orders`. Each of those joins is on the full key of the
table being joined, so every item matches at most one row and the row count can't grow
(no fanout). The test `assert_fct_order_items_matches_source_rows` checks this on every
build: the fact must have exactly as many rows as the source `order_items` table, and more
than zero (11,242 on our subset, 25 on the CI fixture).

Two habits keep reports correct on top of that:

- **Count orders with `count(DISTINCT order_id)`.** A row is a unit, not an order.
- **Collapse to one row per order before using order-level columns.** `delivered_at`,
  `estimated_delivery_date` and `order_status` repeat on every item of an order. Averaging
  delivery times over item rows would count a three-item order three times, so
  [Q3](analytical_queries.md#q3-delivery-time-and-late-deliveries-by-customer-state) first
  groups the fact by order. The same rule will matter when payments are added later: an order
  can have several payments, so they must be summed per order before joining to items.

## Staging layer

Eight staging views (`stg_*`, one per source table) only rename columns to clear names
(for example `order_delivered_carrier_date` becomes `shipped_at`) and cast the Phase 1
domain types to plain types (`text`, `integer`), so the marts don't depend on how the source
schema is defined. The marts are tables; the staging models are views because they are cheap
and always current.

## Tests and documentation

`uv run olist-dbt build` runs 38 data tests after building the models. Each one counts once:

| What is tested | Tests |
|---|---|
| Key uniqueness and non-nullness | `unique` + `not_null` on every key: the fact's `order_item_key`, each dimension's key, and the staging keys (18 tests) |
| Required values | `not_null` on the fact's foreign keys and measures, `customer_unique_id`, `category`, `purchased_at` (12 tests) |
| Relationships | the fact's `product_id`, `seller_id`, `customer_id` and `purchase_date` each exist in their dimension (4 tests) |
| Allowed values | `order_status` is one of Olist's 8 statuses (1 test) |
| Business rules | a shipping deadline never comes before the purchase; items in an order are numbered 1..n with no gaps (2 tests) |
| Expected row count | the fact has one row per source item, and at least one (1 test) |

The singular tests are in [`dbt/tests/`](../dbt/tests/); the generic ones are declared next to
the column descriptions in [`_staging.yml`](../dbt/models/staging/_staging.yml) and
[`_marts.yml`](../dbt/models/marts/_marts.yml). Every model and its key columns have a
description; `uv run olist-dbt docs generate` builds the documentation site (with the lineage
graph) into `dbt/target/`.

**Results:** all 51 nodes pass on our 9,901-order subset
([dbt_build_full.txt](evidence/phase2/dbt_build_full.txt)) and on the CI fixture.

**A test catching bad data:** `scripts/demo_failing_test.sh` loads a copy of the CI fixture in
which one order's shipping deadline is moved to before its purchase. The loader accepts the
row (it is a valid timestamp), but `dbt build` fails on
`assert_shipping_deadline_not_before_purchase` with 2 failing rows (the order has two units).
Reloading the valid fixture puts the original value back and the build passes again. The full
log is in [dbt_test_failure.txt](evidence/phase2/dbt_test_failure.txt).
