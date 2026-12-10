"""Olist marketplace dashboard: two questions answered from the star schema in PostgreSQL.

Run it locally (after the setup in the README):

    uv run streamlit run app/streamlit_app.py

Every number on the page comes from a SQL query on the analytics schema, run as the read-only
role olist_app. Changing a filter re-runs the queries with new bound parameters. Results are
cached for 10 minutes per filter combination; "Refresh data" clears the cache.
"""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime

import altair as alt
import pandas as pd
import streamlit as st

import db
import queries

CACHE_TTL_SECONDS = 600
BAR_BLUE = "#257de0"
# One hue from light to dark for "more revenue" (the lightest step means close to zero).
REVENUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("olist_dashboard")

st.set_page_config(page_title="Olist marketplace dashboard", layout="wide")
RUN_STARTED = datetime.now(UTC)


# --- data access ------------------------------------------------------------------------------

@st.cache_resource(show_spinner="Connecting to PostgreSQL...")
def get_engine():
    """One connection pool per server process, shared by every visitor."""
    return db.create_app_engine()


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner="Querying PostgreSQL...")
def fetch(query: str, params: dict) -> db.QueryResult:
    return db.run_query(get_engine(), queries.SQL[query], params)


def load(query: str, params: dict) -> db.QueryResult:
    """Run (or reuse) one query. On failure, show a short message and stop the page."""
    try:
        return fetch(query, params)
    except Exception as exc:  # every failure becomes a safe message; details go to the log
        log.error("query %s failed: %s: %s", query, type(exc).__name__, exc)
        st.error(db.safe_message(exc))
        st.stop()


# --- formatting helpers -----------------------------------------------------------------------

def month_label(month: str) -> str:
    return queries.month_start(month).strftime("%b %Y")


def category_label(category: str) -> str:
    return category.replace("_", " ")


def brl(amount: float) -> str:
    return f"R$ {amount:,.0f}"


def brl_short(amount: float) -> str:
    if amount >= 1_000_000:
        return f"R$ {amount / 1_000_000:.2f}M"
    if amount >= 10_000:
        return f"R$ {amount / 1_000:,.1f}k"
    return brl(amount)


def provenance(result: db.QueryResult) -> str:
    """Where the numbers came from: PostgreSQL just now, or the cache."""
    when = result.queried_at.strftime("%H:%M:%S UTC")
    if result.queried_at >= RUN_STARTED:
        source = f"queried PostgreSQL just now ({when}, {result.elapsed_ms:,.0f} ms)"
    else:
        minutes = (datetime.now(UTC) - result.queried_at).total_seconds() / 60
        source = (f"reused from the cache; PostgreSQL was queried at {when}, "
                  f"{minutes:.0f} min ago, in {result.elapsed_ms:,.0f} ms")
    return f"{len(result.rows)} rows · {source}"


def show_sql(query: str, params: dict, result: db.QueryResult) -> None:
    with st.expander("Show the SQL and the rows it returned"):
        st.code(queries.SQL[query], language="sql")
        st.caption("Bound parameters, sent to PostgreSQL separately from the SQL text:")
        st.json({key: value.isoformat() if isinstance(value, date) else value
                 for key, value in params.items()})
        st.dataframe(result.rows, hide_index=True)


# --- page -------------------------------------------------------------------------------------

st.title("Olist marketplace dashboard")
st.caption("Orders placed on the Olist marketplace in Brazil, 2016–2018 (a 10% sample of the "
           "public Olist dataset, CC BY-NC-SA 4.0). Every number below is computed by "
           "PostgreSQL from the star schema, through a read-only database role.")

with st.sidebar:
    st.header("Filters")
    if st.button("Refresh data", help="Clear the 10-minute cache so the next view queries "
                                      "PostgreSQL again."):
        fetch.clear()

options = queries.FilterOptions.from_rows(load("filter_options", {}).rows)
if not (options.months and options.states and options.categories):
    st.warning("The star schema is empty. Load the data and run dbt first (see the README).")
    st.stop()

with st.sidebar:
    first_month, last_month = st.select_slider(
        "Purchase period", options=options.months, value=options.default_period(),
        format_func=month_label, key="period",
        help="Months before 2017 and after August 2018 hold only a handful of orders.")
    states = st.multiselect("Customer states", options.states, key="states",
                            placeholder="All states")
    categories = st.multiselect("Product categories", options.categories, key="categories",
                                format_func=category_label, placeholder="All categories")
    top_n = st.slider("Categories in the revenue chart", *queries.TOP_N_RANGE, value=8,
                      key="top_n")
    min_orders = st.slider("Smallest state shown in the delivery chart (delivered orders)",
                           *queries.MIN_ORDERS_RANGE, value=20, key="min_orders")
    st.caption(f"Results are cached for {CACHE_TTL_SECONDS // 60} minutes per filter "
               "combination.")

filters = queries.Filters(first_month, last_month, tuple(states), tuple(categories),
                          top_n=top_n, min_orders=min_orders)
try:
    filters.validate(options)
except queries.InvalidFilter as exc:
    st.warning(str(exc))
    st.stop()

period = f"{month_label(first_month)} to {month_label(last_month)}"
scope = ", ".join(states) if states else "all customer states"
products = (", ".join(category_label(c) for c in categories) if categories
            else "all product categories")
st.markdown(f"**Selection:** purchases from {period} · {scope} · {products}")

# Headline numbers
headline_params = filters.params_for("headline")
headline = load("headline", headline_params)
numbers = headline.rows.to_dict("records")[0]
if numbers["orders"] == 0:
    st.info("No orders match these filters. Widen the purchase period or clear the state or "
            "category filters.")
    st.stop()
delivered = numbers["delivered_orders"] > 0
columns = st.columns(5)
columns[0].metric("Orders", f"{int(numbers['orders']):,}")
columns[1].metric("Units sold", f"{int(numbers['units_sold']):,}")
columns[2].metric("Item revenue (BRL)", brl_short(numbers["item_revenue"]),
                  help="Sum of item prices, without freight. Canceled and unavailable orders "
                       "are left out.")
columns[3].metric("Average days to deliver",
                  f"{numbers['avg_days_to_deliver']:.1f}" if delivered else "n/a",
                  help="From purchase to delivery to the customer, delivered orders only.")
columns[4].metric("Delivered late", f"{numbers['pct_late']:.1f}%" if delivered else "n/a",
                  help="Share of delivered orders that arrived after the date promised at "
                       "purchase.")
st.caption(provenance(headline))
show_sql("headline", headline_params, headline)

# Q1
st.subheader("Q1. Which product categories bring in the most revenue, month by month?")
q1_params = filters.params_for("q1_category_revenue_by_month")
q1 = load("q1_category_revenue_by_month", q1_params)
monthly = q1.rows
named = monthly[~monthly["is_other"].astype(bool)]
if named.empty:
    st.info("No revenue in this selection. Widen the filters.")
else:
    totals = named.groupby("category")["item_revenue"].sum().sort_values(ascending=False)
    labels = {category: f"{category_label(category)} ({brl(total)})"
              for category, total in totals.items()}
    months = [m for m in options.months if first_month <= m <= last_month]
    grid = (named.set_index(["year_month", "category"])[["item_revenue", "units_sold"]]
            .reindex(pd.MultiIndex.from_product([months, list(totals.index)],
                                                names=["year_month", "category"]),
                     fill_value=0)
            .reset_index())
    grid["label"] = grid["category"].map(labels)
    grid["month"] = grid["year_month"].map(month_label)
    heatmap = (
        alt.Chart(grid)
        .mark_rect(cornerRadius=2, stroke="white", strokeWidth=2)
        .encode(
            x=alt.X("year_month:O", title="Purchase month",
                    axis=alt.Axis(labelAngle=-45,
                                  labelExpr="utcFormat(toDate(datum.value + '-01'), '%b %Y')")),
            y=alt.Y("label:N", title=None, sort=[labels[c] for c in totals.index],
                    axis=alt.Axis(labelLimit=320)),
            color=alt.Color("item_revenue:Q", title="Item revenue (BRL)",
                            scale=alt.Scale(range=REVENUE_RAMP),
                            legend=alt.Legend(format=",.0f", gradientLength=180)),
            tooltip=[
                alt.Tooltip("category:N", title="Category"),
                alt.Tooltip("month:N", title="Month"),
                alt.Tooltip("item_revenue:Q", title="Item revenue (BRL)", format=",.2f"),
                alt.Tooltip("units_sold:Q", title="Units sold", format=","),
            ],
        )
        .properties(height=max(220, 34 * len(totals)))
    )
    st.altair_chart(heatmap, width="stretch")
    total_revenue = float(monthly["item_revenue"].sum())
    month_totals = monthly.groupby("year_month")["item_revenue"].sum()
    best_month = month_totals.idxmax()
    leader = totals.index[0]
    st.markdown(
        f"Rows are the {len(totals)} categories with the most item revenue in the selection "
        f"(total in brackets); together they make up "
        f"**{100 * totals.sum() / total_revenue:.0f}%** of its item revenue. "
        f"**{category_label(leader)}** leads with {brl(totals.iloc[0])}. "
        f"The strongest month overall is **{month_label(best_month)}** "
        f"({brl(month_totals.max())}, all categories).")
    st.caption("Item revenue: item prices in BRL, without freight. Canceled and unavailable "
               "orders are left out. " + provenance(q1))
show_sql("q1_category_revenue_by_month", q1_params, q1)

# Q2
st.subheader("Q2. Where do deliveries take longest, and how often do they arrive late?")
q2_params = filters.params_for("q2_delivery_by_state")
q2 = load("q2_delivery_by_state", q2_params)
by_state = q2.rows
if by_state.empty:
    st.info(f"No customer state has at least {min_orders} delivered orders in this selection. "
            "Lower the minimum in the sidebar or widen the filters.")
else:
    order = by_state["customer_state"].tolist()  # slowest first, as sorted by the SQL
    height = max(160, 24 * len(order))
    base = alt.Chart(by_state).encode(
        y=alt.Y("customer_state:N", title="Customer state", sort=order,
                scale=alt.Scale(paddingInner=0.3)),
        tooltip=[
            alt.Tooltip("customer_state:N", title="State"),
            alt.Tooltip("delivered_orders:Q", title="Delivered orders", format=","),
            alt.Tooltip("avg_days_to_deliver:Q", title="Average days to deliver", format=".1f"),
            alt.Tooltip("pct_late:Q", title="Delivered late (%)", format=".1f"),
        ],
    )
    days_chart = base.mark_bar(color=BAR_BLUE, cornerRadiusEnd=4).encode(
        x=alt.X("avg_days_to_deliver:Q", title="Average days from purchase to delivery"),
    ).properties(height=height)
    late_chart = base.mark_bar(color=BAR_BLUE, cornerRadiusEnd=4).encode(
        x=alt.X("pct_late:Q", title="Delivered after the promised date (% of orders)"),
    ).properties(height=height)
    left, right = st.columns(2)
    left.altair_chart(days_chart, width="stretch")
    right.altair_chart(late_chart, width="stretch")
    slowest, fastest = by_state.iloc[0], by_state.iloc[-1]
    most_late = by_state.loc[by_state["pct_late"].idxmax()]
    st.markdown(
        f"Slowest: **{slowest['customer_state']}**, {slowest['avg_days_to_deliver']:.1f} days on "
        f"average. Fastest: **{fastest['customer_state']}**, "
        f"{fastest['avg_days_to_deliver']:.1f} days. Most often late: "
        f"**{most_late['customer_state']}**, {most_late['pct_late']:.1f}% of its delivered "
        "orders.")
    st.caption(f"Delivered orders only, each counted once. States with fewer than {min_orders} "
               "delivered orders in the selection are left out. " + provenance(q2))
show_sql("q2_delivery_by_state", q2_params, q2)

with st.expander("About this dashboard"):
    st.markdown(
        "- **Data:** the star schema built by dbt (`analytics.fct_order_items` with the "
        "customer, product and date dimensions), loaded from a 10% sample of the public Olist "
        "dataset.\n"
        "- **Measures:** item revenue is the sum of item prices in BRL, without freight. Days to "
        "deliver run from the purchase time to the delivery time. An order is late when it "
        "arrived after the date promised at purchase.\n"
        "- **Filters:** every change re-runs the SQL with the new values as bound parameters. "
        "Values are checked against the lists PostgreSQL returned before any query runs.\n"
        f"- **Caching:** results are kept for {CACHE_TTL_SECONDS // 60} minutes per filter "
        "combination, so repeated views do not query the database again. The line under each "
        "chart says whether its numbers came from PostgreSQL just now or from the cache. "
        "Refresh data clears the cache.\n"
        "- **Access:** the dashboard logs in as `olist_app`, which can only read the five star "
        "schema tables. Its connection to a hosted database is encrypted (TLS).")
