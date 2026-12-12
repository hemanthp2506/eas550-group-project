# Dashboard screenshots

Taken on 11 December 2026 from the dashboard running locally, as in
[Running everything locally](../deployment.md#running-everything-locally): `uv run streamlit run
app/streamlit_app.py` against the Docker PostgreSQL database, logged in as the read-only `olist_app`
role. They are not from the Render deployment. The browser window was 1,440 pixels wide; the
full-page shots are as tall as the page.

| File | Filters | What it shows |
|---|---|---|
| [01_overview.png](01_overview.png) | The defaults: Jan 2017 to Aug 2018, all states, all categories | The whole page. The headline row reads 9,759 orders, 11,153 units sold, R$ 1.31M item revenue, 12.6 days to deliver on average and 6.7% delivered late. The Q1 heatmap shows the 8 categories with the most item revenue, month by month (health beauty leads with R$ 118,301). The Q2 bars cover 23 states: SE is the slowest (26.7 days) and the most often late (20.0%), SP the fastest (8.7 days). |
| [02_filtered.png](02_filtered.png) | Jan 2018 to Aug 2018, states SP and RJ | The same page after two filters change, with every number recomputed by PostgreSQL: 2,937 orders, 3,392 units sold, R$ 376.2k, 9.9 days and 6.6% late. watches gifts now leads Q1 (R$ 36,871), and Q2 has only RJ (15.7 days, 11.5% late) and SP (8.2 days). |
| [03_sql_and_rows.png](03_sql_and_rows.png) | The defaults | The "Show the SQL and the rows it returned" panel under the Q2 chart, opened: the query text with its `:name` placeholders, the parameter values sent to PostgreSQL separately from that text, and the rows that came back (the table scrolls; the first ten are visible). |
| [04_empty_selection.png](04_empty_selection.png) | Jan 2017 to Aug 2018, state AC, category bed bath table | No order in the sample matches, so the page shows a message saying so, and how to widen the selection, instead of charts. |

Two details in 03:

- The period's last month is sent as the first day after it (`end_day` is 2018-09-01) and the query
  keeps purchases before that day, so all of August 2018 counts.
- With no state or category picked, `all_states` and `all_categories` are `true` and the empty lists
  are ignored.

To take them again, run the app locally, open http://localhost:8501 in a window about 1,440 pixels
wide, set the filters above and capture the page. The 10% sample does not depend on file order or a
random seed (see [subset.py](../../src/olist_pipeline/subset.py)), so a database loaded from the same
Olist files gives the same numbers.
