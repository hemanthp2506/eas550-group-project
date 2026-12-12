# The dashboard

The dashboard answers two questions about the Olist marketplace from the star schema in
PostgreSQL. Every number on the page comes from a SQL query, run as the read-only `olist_app`
login or reused from a 10-minute cache. [architecture.md](architecture.md) shows how the parts
fit together, and [screenshots/](screenshots/README.md) has pictures of the states described
here.

## What is on the page

From top to bottom:

1. **Sidebar:** the **Refresh data** button, five filters and a note on caching.
2. **Selection line:** the current filters in words, for example "purchases from Jan 2017 to
   Aug 2018 · all customer states · all product categories".
3. **Headline row:** five measures for the selection, a provenance line and a "Show the SQL"
   panel.
4. **Q1:** a heatmap, a sentence that sums it up, a caption and a "Show the SQL" panel.
5. **Q2:** two bar charts, a sentence that sums them up, a caption and a "Show the SQL" panel.
6. **About this dashboard:** a short panel on the data, measures, filters, caching and access.

Each query is a plain file in [sql/dashboard/](../sql/dashboard/), linted in CI like the rest of
the SQL:

| Query | Returns | Feeds |
|---|---|---|
| [filter_options.sql](../sql/dashboard/filter_options.sql) | every month, customer state and product category in the star schema | the filter lists and the checks on them |
| [headline.sql](../sql/dashboard/headline.sql) | one row: orders, units sold, item revenue, delivered orders, average days to deliver, percent late | the headline row |
| [q1_category_revenue_by_month.sql](../sql/dashboard/q1_category_revenue_by_month.sql) | one row per purchase month and category, with the top categories named and the rest grouped as "Other categories" | the Q1 heatmap and sentence |
| [q2_delivery_by_state.sql](../sql/dashboard/q2_delivery_by_state.sql) | one row per customer state | the Q2 bar charts and sentence |

## The two questions

### Q1. Which product categories bring in the most revenue, month by month?

A heatmap:

- **Rows:** the top categories by item revenue in the selection, 8 by default (the
  "Categories in the revenue chart" slider), sorted from most revenue down. Each label carries
  the category's total for the selection in brackets.
- **Columns:** the purchase months in the selected period.
- **Cells:** a cell's colour is that category's item revenue in that month, on a single blue
  scale from light (the lowest cell shown) to dark (the highest). The legend gives the range. A
  month in which a category sold nothing is drawn as zero.
- **Hover:** hovering over a cell shows the category, month, item revenue and units sold.

The heatmap answers both halves of the question at once. Reading along a row shows how one
category moves through the months, and reading down a column shows which categories led that
month. Eight lines over twenty months would be much harder to read.

The SQL ranks categories by their revenue over the whole selection, keeps the top N under their
own names and adds up all the others as "Other categories". The heatmap draws only the named
rows, but the Other rows still count in the sentence under the chart. That sentence gives the
share of the selection's revenue the named categories make up, the leading category, and the
strongest month across all categories.

### Q2. Where do deliveries take longest, and how often do they arrive late?

Two horizontal bar charts side by side, with one row per customer state:

- **Left chart:** the average number of days from purchase to delivery.
- **Right chart:** the percentage of delivered orders that arrived after the date promised at
  purchase.
- **Row order:** the same in both charts, slowest state first, with ties in alphabetical order.
  Each state's speed and its lateness therefore sit on the same line across the page.
- **Hover:** hovering shows the state, its number of delivered orders and both measures.

The two measures are in different units (days and percent), so they get two charts that share
the state axis rather than one chart with two scales.

Some states are left out: those with fewer delivered orders in the selection than the "Smallest
state shown in the delivery chart" slider allows (20 by default). This keeps an average over a
handful of orders from topping the chart. The sentence under the charts names the slowest
state, the fastest and the one most often late.

## Measures

Every measure starts from `analytics.fct_order_items`, which has one row per item sold (one
unit). Each order's purchase time, delivery time and promised date are copied onto each of its
items. An item is in the selection when:

- its order was bought in the period: `purchase_date >= :first_day AND purchase_date < :end_day`;
- its customer's state is one of the chosen states, or no state is chosen;
- its product's category is one of the chosen categories, or no category is chosen.

The sales measures also leave out canceled and unavailable orders. The delivery measures keep
only orders with status `delivered` and a recorded delivery time.

| Measure | Shown in | Definition |
|---|---|---|
| Orders | headline | Distinct orders with at least one item in the selection, without canceled and unavailable orders. With a category filter, an order counts if any of its items is in a chosen category. |
| Units sold | headline | The number of items in the selection, without canceled and unavailable orders. An order line of three identical items counts as three. |
| Item revenue (BRL) | headline, Q1 | The sum of item prices in Brazilian reais over those same items. **Excludes** freight (kept separately in the fact table as `freight_value`) and canceled and unavailable orders. **Includes** every other status, so orders that were shipped, invoiced or still processing when the data was collected count too. Prices are as listed at purchase; payments, vouchers and instalments are not in the star schema. |
| Delivered orders | Q2 rows, hover | Orders with status `delivered` and a recorded delivery time, each counted once. |
| Average days to deliver | headline, Q2 | The mean, over delivered orders, of delivery time minus purchase time in days, including fractions of a day, rounded to one decimal. Shown as "n/a" when nothing in the selection has been delivered. |
| Delivered late | headline, Q2 | The percentage of delivered orders whose delivery date (the calendar day it arrived) is after the estimated delivery date the customer was given at purchase. Arriving on the promised day counts as on time. Rounded to one decimal. |
| Share of revenue | Q1 sentence | Item revenue of the named categories divided by item revenue of the whole selection, Other categories included. |
| Strongest month | Q1 sentence | The purchase month with the most item revenue across all categories. |

The delivery measures first collapse the fact table to one row per order, so an order with five
items weighs the same as an order with one. The time fields come from the Olist orders file:

- purchase time is `order_purchase_timestamp`;
- delivery time is `order_delivered_customer_date`;
- the promised date is `order_estimated_delivery_date`.

Revenue is shown rounded: R$ 1.31M and R$ 376.2k on the headline row, and whole reais (R$ 118,301)
next to each category.

## Filters and how they reach the SQL

| Filter | Control | Default | Bound parameters | Used by | Checks in [queries.py](../app/queries.py) |
|---|---|---|---|---|---|
| Purchase period | slider over the months | Jan 2017 to Aug 2018 | `first_day`, `end_day` (dates; the end is exclusive) | all three queries | Each month must have the form `YYYY-MM` and be one of the months PostgreSQL returned. The first month must not be after the last. |
| Customer states | multiselect; none chosen means all | all | `all_states` (true when none is chosen), `states` (a list, sent as an array) | all three queries | No repeats. Every value must be in the list PostgreSQL returned. |
| Product categories | multiselect, with underscores shown as spaces; none chosen means all | all | `all_categories`, `categories` | all three queries | The same as for states. |
| Categories in the revenue chart | slider, 3 to 12 | 8 | `top_n` | Q1 only | A whole number from 3 to 12. |
| Smallest state shown in the delivery chart | slider, 1 to 200 | 20 | `min_orders` | Q2 only | A whole number from 1 to 200. |

How a filter value gets to PostgreSQL:

1. **Allowed values.** The lists of allowed values come from `filter_options.sql`, so the
   controls offer only values that exist in the star schema.
2. **Checks.** `Filters.validate` checks every value again before any query runs. A value that
   fails a check stops the page with a short warning, such as "Choose customer states from the
   list.", and nothing is sent to the database.
3. **Parameters.** `Filters.params_for` turns the selection into parameters:
   - two dates for the period;
   - a true/false flag plus a list for states, and the same for categories;
   - whole numbers for `top_n` and `min_orders`.
4. **Fixed SQL text.** [db.run_query](../app/db.py) runs the SQL file unchanged, through
   SQLAlchemy `text()` with `:name` placeholders. "No state chosen" is handled inside the SQL by
   `(:all_states OR c.state = any(:states))`, so the text never changes with the filters.
5. **Values sent separately.** psycopg 3 sends the statement and the values to PostgreSQL
   separately (server-side binding), so a value can never become part of the SQL. We checked
   this by reading a running statement back from `pg_stat_activity` as `olist_app`: it arrives
   as `SELECT $1 ...`, with the value sent on its own.

## Period labels

- **Where the months come from.** The period slider offers every month in
  `analytics.dim_dates`: 25 months, Sep 2016 to Sep 2018. They are stored as `YYYY-MM` and shown
  as "Jan 2017". The heatmap's month axis and the selection line use the same labels.
- **Both ends included.** On screen both end months are included. "Jan 2017 to Aug 2018" is sent
  as `first_day = 2017-01-01` and `end_day = 2018-09-01`, and the SQL keeps purchases on or after
  the first day and before the end day. The whole of August therefore counts, whatever the time
  of day.
- **Purchase month.** An order belongs to the month it was bought in, even if it was delivered
  in a later month.
- **Default period.** The default is Jan 2017 to Aug 2018, if the data covers those months, and
  otherwise every month. The months outside it hold only a handful of orders (see
  [Limitations](#limitations)). The slider's help text says so.

## Caching

- **The connection.** `get_engine()` uses `st.cache_resource`. The SQLAlchemy engine is
  created once per server process and shared by every visitor and every rerun. It is a small
  pool: 2 connections, up to 3 more under load, checked before use and renewed after 5 minutes
  because hosted databases drop idle connections. The read-only check on the login runs when the
  engine is created, so once per process rather than once per page view.
- **Query results.** `fetch(query, params)` uses `st.cache_data(ttl=600)`. Streamlit keys the
  cache on the arguments, so each query gets one entry per combination of filter values, kept
  for 10 minutes. The cache is shared by all visitors of the same server process, and each
  visitor gets their own copy of the rows. Failed queries are not cached.
- **Why cache at all.** Streamlit reruns the whole script on every click. Without the cache,
  every filter change, even going back to a setting already seen, would query the database
  again. The data only changes when the pipeline reloads it, so 10 minutes costs no freshness. It
  also means fewer queries to a free-tier database that sleeps when idle.
- **Refresh data.** The button calls `fetch.clear()`. This empties the results cache, so the
  page queries PostgreSQL again; the connection pool is kept. Use it after reloading the
  database, or after a "could not be reached" message.
- **The provenance line.** This line sits under the headline row and in the caption under each
  chart. It says how many rows came back and where they came from:
  - "queried PostgreSQL just now (01:43:32 UTC, 34 ms)" when the query ran during this page run;
  - "reused from the cache; PostgreSQL was queried at 01:43:32 UTC, 3 min ago, in 34 ms" when it
    did not.

  Each result carries the time its query ran. If that is earlier than the start of the current
  page run, the result came from the cache.

## "Show the SQL" panels

The headline row and both charts each have a closed panel, "Show the SQL and the rows it
returned". Opening one shows:

1. the SQL file exactly as it was run, comments included;
2. the bound parameters, as JSON, with dates in `YYYY-MM-DD` form;
3. the rows PostgreSQL returned, as a scrollable table.

Anyone can check a chart against the rows behind it, and see that the filter values travel as
parameters rather than inside the SQL. [Screenshot 03](screenshots/03_sql_and_rows.png) shows the
Q2 panel open.

## Empty results and errors

| Situation | What the page shows |
|---|---|
| The star schema has no months, states or categories | "The star schema is empty. Load the data and run dbt first (see the README)." |
| A filter value fails a check | The check's own message, for example "Choose months from the list." No query runs. |
| No order matches the filters | "No orders match these filters. Widen the purchase period or clear the state or category filters." Nothing else is drawn ([screenshot 04](screenshots/04_empty_selection.png)). |
| Orders match, but none has been delivered | The two delivery measures show "n/a". |
| No state reaches the minimum number of delivered orders | "No customer state has at least 20 delivered orders in this selection. Lower the minimum in the sidebar or widen the filters." (with the current minimum) |
| Q1 finds no revenue | "No revenue in this selection. Widen the filters." This is a guard; with orders in the selection it should not happen. |
| `APP_DATABASE_URL` is missing, malformed or not PostgreSQL | "The dashboard is not configured yet: APP_DATABASE_URL is not set.", or a similar one-line message |
| The login can do more than read the star schema | "The dashboard's database login can do more than read the star schema. Point APP_DATABASE_URL at the read-only role instead." |
| A query runs for more than 10 seconds | "The query took longer than 10 seconds and was stopped. Try a shorter period or fewer filters." |
| The database can't be reached (asleep, or a network problem) | "The database could not be reached. It may be waking up after being idle; wait a few seconds and press Refresh data." |
| Anything else | "The query could not be completed. Press Refresh data to try again." |

The messages never include the error's own text, which can name the host or the role. The full
error goes only to the server log (Render's log in the cloud), together with the query's name.

## Findings at the default filters

These numbers are from the local database on 11 December 2026, with the default filters: Jan
2017 to Aug 2018, all states, all categories, 8 categories and a 20-order minimum. They match
[screenshot 01](screenshots/01_overview.png).

**Headline:**

| Measure | Value |
|---|---|
| Orders | 9,759 |
| Units sold | 11,153 |
| Item revenue | R$ 1,314,342 |
| Delivered orders | 9,602 |
| Average days to deliver | 12.6 |
| Delivered late | 6.7% |

Item revenue includes 156 orders that were shipped, invoiced or still processing (R$ 22,688). It
leaves out 54 canceled orders (R$ 9,805). One order marked delivered has no delivery time, so
the delivery measures use 9,602 of the 9,603 delivered orders.

**Q1, revenue by category and month:**

- **Concentration.** The top 8 categories bring in 55% of item revenue.
- **The top two are close.** health beauty (R$ 118,301) and watches gifts (R$ 118,143) are only
  R$ 158 apart.
- **Units versus revenue.** bed bath table is third by revenue (R$ 105,812) but first by units
  (1,173). Its average item price is about R$ 90, against R$ 130 for health beauty and R$ 211 for
  watches gifts.
- **Growth.** Revenue more than doubled. The average month in Jan–Aug 2018 brought in R$ 87,786,
  against R$ 38,783 in Jan–Aug 2017 (+126%).
- **Strongest month.** Nov 2017 (R$ 107,884 from 776 orders) was almost twice Oct 2017 (R$ 57,217
  from 409). November 2017 includes Black Friday (24 November). Mar 2018 comes next (R$ 103,272).
- **Each leader peaks at a different time.** watches gifts was strongest in Jan 2018
  (R$ 12,046), bed bath table in Nov 2017 (R$ 10,774) and health beauty in Aug 2018 (R$ 13,551).

**Q2, delivery by customer state:**

- **States shown.** 23 states have at least 20 delivered orders. AM (13), RR (6), AP (6) and AC
  (5) are left out.
- **SP is fastest.** São Paulo averages 8.7 days and 4.8% late over 4,022 delivered orders, 42%
  of all delivered orders. The other states together average 15.4 days and 8.1% late.
- **Slowest and most often late.** The slowest states are SE (26.7 days), AL (23.6) and PA
  (22.0). The most often late are SE (20.0%), AL (18.4%), PI (18.2%) and MA (17.7%). All of them
  are in the North and Northeast.
- **RJ stands out in the Southeast.** It averages 15.4 days and 11.3% late over 1,258 orders,
  more than twice SP's late share. MG and PR average 12.4 days with 5.4% late and 12.1 days with
  3.0% late.
- **Why late deliveries are rare.** The promised dates are generous. Across the same 9,602
  delivered orders, the promised date was on average 24.3 days after purchase (19.8 in SP and
  27.6 elsewhere), almost twice the 12.6 days deliveries actually took. These promised-date
  figures come from the same rows but are not shown on the page.

## Limitations

- **A 10% sample.** The database holds 9,901 of the 99,441 Olist orders, picked by a hash of
  `order_id` (so the same orders every time).
  - Totals are about a tenth of the whole marketplace.
  - Small states have very few orders, which is why the delivery chart has a minimum. Even SE,
    the slowest state, rests on 25 delivered orders.
  - Narrow filters often match nothing. In the default period, 59% of the 1,944 pairs of one
    state and one category have no orders.
- **Thin months at the edges.** Counting orders the dashboard's way:
  - Sep–Dec 2016 hold 26 orders between them, all in October;
  - Sep 2018 holds one order, not yet delivered;
  - Jan 2017 has only 80 orders, against 400–800 a month from mid-2017, so early 2017 looks pale
    on the heatmap partly because the marketplace was still small.

  The default period leaves out the edge months, 27 orders in all.
- **What revenue means.** Item revenue is list prices in BRL, not adjusted for inflation,
  without freight and without what customers actually paid (vouchers, instalments). It includes
  orders that had not been delivered yet when the data was collected.
- **What late means.** "Late" compares the delivery day with the estimate shown at purchase, by
  calendar day. Olist's estimates are generous (see above), so this measures broken promises,
  not slow deliveries; the days chart covers speed.
- **Where "state" points.** Customer state is where the customer lives. The seller's location is
  not used, so a slow state may simply be far from where most sellers are.
- **A fixed snapshot.** The data ends in September 2018. Because of the 10-minute cache, a
  reloaded database appears within 10 minutes, or at once after **Refresh data**.
- **Free-tier cold starts.** These come from hosting, not from the queries; see
  [deployment.md](deployment.md#cold-starts).
  - Render's free web service sleeps after 15 minutes without visitors, and the next visit waits
    about a minute while it starts.
  - Neon's free database pauses after 5 minutes without queries, and the first query wakes it,
    which Neon says takes a few hundred milliseconds.
  - A query that arrives while the database is waking up gets the "could not be reached"
    message; waiting a few seconds and pressing **Refresh data** fixes it.
