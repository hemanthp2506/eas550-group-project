# Reconciliation

We check that nothing is lost, duplicated or changed as the data moves from the source files to
the dashboard. [sql/reconciliation.sql](../sql/reconciliation.sql) is one read-only query that
puts the counts and money totals of every layer side by side:

```bash
uv run olist-query sql/reconciliation.sql
```

It needs the owner login. The dashboard's read-only login can't see the `olist` and `ingest`
schemas or the staging views.

## From the source files to the subset

The loader reads the full Olist files and keeps a fixed 10% of the orders, plus everything
those orders refer to. It records what it read and kept in the `ingest` schema:

| Source file | Rows read | Kept in the subset |
|---|---:|---:|
| Orders | 99,441 | 9,901 |
| Order items | 112,650 | 11,242 |
| Customers | 99,441 | 9,901 |
| Products | 32,951 | 6,619 |
| Sellers | 3,095 | 1,617 |
| Category translations | 71 | 69 |

Only the products, sellers and categories that appear in the kept orders are loaded. No rows
were rejected. Three seller cities were corrected: accents folded to plain letters, extra
spaces removed, and one value that isn't a place name left empty. The original values are kept
in `ingest.data_issues`.

## Layer by layer

Results on the local database. The raw output is in
[reconciliation_local.md](evidence/phase3/reconciliation_local.md).

| Measure | Recorded at load | 3NF (`olist`) | Staging views | Star schema | Status |
|---|---:|---:|---:|---:|---|
| Orders | 9,901 | 9,901 | 9,901 | | match |
| Orders with at least one item | | 9,843 | 9,843 | 9,843 | match |
| Units sold (order items) | 11,242 | 11,242 | 11,242 | 11,242 | match |
| Order lines (one product in one order) | 10,231 | 10,231 | 10,231 | 10,231 | match |
| Seller shipments (one seller in one order) | 9,997 | 9,997 | 9,997 | 9,997 | match |
| Item price total (BRL) | 1,329,141.86 | 1,329,141.86 | 1,329,141.86 | 1,329,141.86 | match |
| Freight total (BRL) | 224,877.74 | 224,877.74 | 224,877.74 | 224,877.74 | match |
| Customer records (one per order) | 9,901 | 9,901 | 9,901 | 9,901 | match |
| Customers (people) | 9,866 | 9,866 | 9,866 | 9,866 | match |
| Products | 6,619 | 6,619 | 6,619 | 6,619 | match |
| Sellers | 1,617 | 1,617 | 1,617 | 1,617 | match |
| Product categories | 71 | 71 | 71 | 71 | match |
| Calendar days, first to last purchase | | 729 | 729 | 729 | match |
| Fact rows without a matching dimension row | | | | 0 | match |

- **Recorded at load** shows the counts and totals the loader wrote to `ingest.table_loads` and
  `ingest.run_measures` in its latest successful run. A difference here would mean the tables
  changed after loading.
- **3NF** and **Staging views** count the `olist` tables and dbt's thin views over them, as
  they are now.
- **Star schema** counts `fct_order_items` and the dimensions. For people and categories it
  counts distinct values: `customer_unique_id` in `dim_customers`, and the category key in
  `dim_products`.
- A blank cell means that layer has no such measure. In particular, the star schema has no
  table of all orders.

## Where and why counts change

The money totals never change. These counts do, for reasons that follow from the design:

- **9,901 orders, but 9,843 in the fact table.** 58 orders have no items at all: 44 marked
  unavailable and 14 canceled. The fact table has one row per item, so an order with no items
  can't appear in it. Those orders stay in `olist.orders` and `stg_orders`, and any question
  about them has to start there.
- **10,231 order lines become 11,242 units.** The normalized schema stores each product in an
  order once, with its unit price, in `olist.order_lines`. `olist.order_items` has one row per
  unit. 706 lines have more than one unit (up to 10), which adds 1,011 rows. Money therefore has
  to be summed per unit, by joining items to lines, or the totals come out short. The fact table
  does exactly that, so its totals match the loader's to the cent.
- **9,901 customer records, 9,866 people.** Olist issues a new `customer_id` for every order,
  so `dim_customers` has one record per order. A few people ordered more than once (35 extra
  records), so counting people means counting distinct `customer_unique_id`.
- **71 categories, 72 labels.** All 71 categories are used by the kept products. Two have no
  English name (`pc_gamer` and `portateis_cozinha_e_preparadores_de_alimentos`) and keep their
  Portuguese key as the label. 90 products have no category at all, and `dim_products` labels
  them `uncategorized`, which makes 72 distinct labels.
- **729 days.** `dim_dates` has a row for every day from the first purchase (13 September 2016)
  to the last (11 September 2018), including days without orders.

## The dashboard

The dashboard reads only the star schema, so it starts from these totals. Its tests in
[tests/dashboard/](../tests/dashboard/) compare what the dashboard's queries return with
independent counts on the fact table. They cover the headline numbers, the state filter, the
category revenue adding up (including the rest grouped as "Other categories"), and each
delivered order being counted once.

## On Neon

After the hosted database is loaded (see [deployment.md](deployment.md)), the same query runs
there:

```bash
OLIST_ENV_FILE=.env.neon uv run olist-query sql/reconciliation.sql
```

Every row should match with the same figures, because the source files and the subset rule
are the same.
