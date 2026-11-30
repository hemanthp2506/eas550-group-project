# Analytical queries (Phase 2)

Three queries on the star schema answer questions the application will show later. They are
plain SQL in [`sql/analytics/`](../sql/analytics/), linted by SQLFluff in CI. Run them with:

```bash
uv run olist-dbt build
uv run olist-query sql/analytics/q1_top_categories_by_month.sql sql/analytics/q2_seller_freight_share.sql sql/analytics/q3_delivery_by_customer_state.sql
```

Full results on our 9,901-order subset: [query_results.md](evidence/phase2/query_results.md).
Across the set the queries use joins (fact to dimensions), aggregation, three CTEs and two
window functions.

## Q1. Top categories by month

**Question:** which product categories bring in the most item revenue each month?
[`q1_top_categories_by_month.sql`](../sql/analytics/q1_top_categories_by_month.sql)

**How it works:** a CTE totals units, orders and item revenue per month and category (fact
joined to `dim_products` and `dim_dates`). Two window functions then rank the categories within
each month and compute each one's share of that month's revenue; the query keeps the top 3.
Canceled and unavailable orders are left out, because they are not real sales.

**Measures:** `units_sold` (fact rows), `orders` (`count(DISTINCT order_id)`), `item_revenue`
(sum of `item_price`, BRL, without freight), `pct_of_month` (share of that month's revenue).

**What it shows:** no category dominates. The top category usually takes only about 9–15% of a
month's revenue. Watches and gifts lead in 5 months and health and beauty in 4 (including every
month from June to August 2018), while bed, bath and table leads the November 2017 peak with
110 units. The first and last months (October 2016 and September 2018) have only a handful of
orders, so their rankings mean little.

| year_month | rank | category | units | orders | item_revenue | % of month |
|---|---:|---|---:|---:|---:|---:|
| 2017-11 | 1 | bed_bath_table | 110 | 88 | 10,774.44 | 10.0 |
| 2017-11 | 2 | computers_accessories | 60 | 51 | 10,168.52 | 9.4 |
| 2017-11 | 3 | watches_gifts | 50 | 47 | 9,188.47 | 8.5 |
| 2018-08 | 1 | health_beauty | 79 | 75 | 13,551.13 | 15.4 |

## Q2. Sellers whose freight is high compared with their prices

**Question:** which sellers charge the most freight compared with the price of what they sell?
[`q2_seller_freight_share.sql`](../sql/analytics/q2_seller_freight_share.sql)

**How it works:** the fact joined to `dim_sellers`, grouped by seller, keeping sellers with at
least 30 units sold so that one-off sales don't top the list.

**Measures:** `avg_unit_price` and `avg_unit_freight` (BRL per unit), and
`freight_pct_of_price` = total freight / total item revenue, i.e. how much shipping adds to
what customers pay for the items.

**What it shows:** the top sellers sell cheap items with normal freight. The first one's
average item costs R$ 17.07 and its average freight is R$ 15.64, so shipping nearly doubles
the bill (91.7%). Most of the top ten are in São Paulo state; the one from São Luís (MA) sells
pricier items (R$ 95.34) and has the highest average freight (R$ 36.17), which fits shipping
from farther away.

## Q3. Delivery time and late deliveries by customer state

**Question:** how long do deliveries take in each customer state, and how often are they late?
[`q3_delivery_by_customer_state.sql`](../sql/analytics/q3_delivery_by_customer_state.sql)

**How it works:** order dates repeat on every item row of the fact, so a CTE first collapses
the fact to one row per delivered order (otherwise multi-item orders would count several
times). That is then joined to `dim_customers` and grouped by state, keeping states with at
least 50 delivered orders.

**Measures:** `avg_days_to_deliver` (purchase to delivery, in days), `pct_late` (share of
orders delivered after the promised date), `avg_order_value` (items + freight, BRL).

**What it shows:** São Paulo, by far the largest market (4,031 orders), gets its orders in
8.8 days on average and only 4.8% arrive late. Paraná has the lowest late share (3.0%).
Customers in the North and Northeast wait about 18–22 days, and Maranhão (17.7%) and Ceará
(16.0%) see late deliveries most often. Rio de Janeiro stands out among the big markets with
11.3% late.

| customer_state | delivered_orders | avg_days_to_deliver | pct_late | avg_order_value |
|---|---:|---:|---:|---:|
| MA | 62 | 20.2 | 17.7 | 210.66 |
| CE | 125 | 20.7 | 16.0 | 192.51 |
| RJ | 1,260 | 15.5 | 11.3 | 164.33 |
| SP | 4,031 | 8.8 | 4.8 | 141.82 |
| PR | 505 | 12.1 | 3.0 | 164.67 |

These figures come from a 10% sample of Olist orders, so small states are noisy; the
50-order minimum keeps the noisiest out.
