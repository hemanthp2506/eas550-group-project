"""The dashboard's queries: correct numbers, filters that change them, and input checks.

Each total is cross-checked against a plain query on the fact table run with the loader's
connection, so a mistake in a dashboard query (a wrong join, an order counted twice, an off
by one month) shows up as a mismatch.
"""

from __future__ import annotations

import pytest
from sqlalchemy import text

import queries
from queries import Filters, InvalidFilter

SALES = """
    SELECT count(DISTINCT f.order_id) AS orders, count(*) AS units, coalesce(sum(f.item_price), 0) AS revenue
    FROM analytics.fct_order_items AS f
    INNER JOIN analytics.dim_customers AS c ON f.customer_id = c.customer_id
    WHERE f.order_status NOT IN ('canceled', 'unavailable')
      AND f.purchase_date >= :first_day AND f.purchase_date < :end_day
      AND (:all_states OR c.state = ANY(:states))
"""


def direct(owner_engine, sql: str, filters: Filters):
    with owner_engine.connect() as conn:
        return conn.execute(text(sql), filters.selection_params()).one()


def test_filter_options_come_from_the_star_schema(options):
    assert options.months == tuple(sorted(options.months))
    assert all(queries.MONTH_PATTERN.match(month) for month in options.months)
    assert options.states and all(len(state) == 2 and state.isupper() for state in options.states)
    assert options.categories
    first, last = options.default_period()
    assert first in options.months and last in options.months and first <= last


def test_headline_matches_an_independent_count(run, app_engine, owner_engine, everything):
    headline = run(app_engine, "headline", everything).iloc[0]
    expected = direct(owner_engine, SALES, everything)
    assert headline["orders"] == expected.orders > 0
    assert headline["units_sold"] == expected.units
    assert headline["item_revenue"] == pytest.approx(float(expected.revenue))


def test_state_filter_changes_the_numbers(run, app_engine, owner_engine, everything, options):
    state = options.states[0]
    one_state = Filters(everything.first_month, everything.last_month, states=(state,))
    all_orders = run(app_engine, "headline", everything).iloc[0]["orders"]
    state_orders = run(app_engine, "headline", one_state).iloc[0]["orders"]
    assert 0 < state_orders < all_orders
    assert state_orders == direct(owner_engine, SALES, one_state).orders


def test_one_month_selection_ends_at_the_month_end(run, app_engine, owner_engine, options):
    month = options.months[len(options.months) // 2]
    one_month = Filters(month, month)
    assert one_month.selection_params()["end_day"] == queries.month_start(month, months_later=1)
    headline = run(app_engine, "headline", one_month).iloc[0]
    assert headline["orders"] == direct(owner_engine, SALES, one_month).orders


def test_q1_revenue_adds_up_and_groups_the_rest(run, app_engine, everything):
    top3 = Filters(everything.first_month, everything.last_month, top_n=3)
    monthly = run(app_engine, "q1_category_revenue_by_month", top3)
    named = set(monthly.loc[~monthly["is_other"], "category"])
    assert 0 < len(named) <= 3
    assert set(monthly.loc[monthly["is_other"], "category"]) <= {"Other categories"}
    revenue = run(app_engine, "headline", top3).iloc[0]["item_revenue"]
    assert monthly["item_revenue"].sum() == pytest.approx(revenue)


def test_category_filter_keeps_only_that_category(run, app_engine, everything):
    leader = (run(app_engine, "q1_category_revenue_by_month", everything)
              .query("not is_other").groupby("category")["item_revenue"].sum().idxmax())
    only = Filters(everything.first_month, everything.last_month, categories=(leader,))
    monthly = run(app_engine, "q1_category_revenue_by_month", only)
    assert set(monthly["category"]) == {leader}


def test_q2_counts_each_delivered_order_once(run, app_engine, owner_engine, everything):
    by_state = run(app_engine, "q2_delivery_by_state", everything)
    delivered = direct(owner_engine, """
        SELECT count(DISTINCT order_id) AS orders FROM analytics.fct_order_items
        WHERE order_status = 'delivered' AND delivered_at IS NOT NULL
          AND purchase_date >= :first_day AND purchase_date < :end_day""", everything)
    assert by_state["delivered_orders"].sum() == delivered.orders > 0
    assert by_state["pct_late"].between(0, 100).all()
    assert (by_state["avg_days_to_deliver"] > 0).all()
    assert by_state["avg_days_to_deliver"].is_monotonic_decreasing


def test_q2_minimum_hides_small_states(run, app_engine, everything):
    by_state = run(app_engine, "q2_delivery_by_state", everything)
    cutoff = int(by_state["delivered_orders"].max())
    strict = Filters(everything.first_month, everything.last_month, min_orders=cutoff)
    kept = run(app_engine, "q2_delivery_by_state", strict)
    assert len(kept) < len(by_state)
    assert (kept["delivered_orders"] >= cutoff).all()


def test_filter_values_are_bound_not_pasted_into_the_sql(run, app_engine, everything, options):
    hostile = Filters(everything.first_month, everything.last_month,
                      categories=("x' OR '1'='1",))
    with pytest.raises(InvalidFilter):
        hostile.validate(options)
    # Even past the checks, the value is only ever compared as data: nothing matches it.
    assert run(app_engine, "headline", hostile).iloc[0]["orders"] == 0


@pytest.mark.parametrize("change", [
    {"first_month": "2017-13"},
    {"last_month": "1999-01"},
    {"states": ("XX",)},
    {"states": ("SP", "SP")},
    {"categories": ("no_such_category",)},
    {"top_n": 99},
    {"top_n": True},
    {"min_orders": 0},
])
def test_unknown_filter_values_are_rejected(options, change):
    values = {"first_month": options.months[0], "last_month": options.months[-1], **change}
    if "states" in change and change["states"] == ("SP", "SP") and "SP" not in options.states:
        values["states"] = (options.states[0],) * 2
    with pytest.raises(InvalidFilter):
        Filters(**values).validate(options)


def test_reversed_period_is_rejected(options):
    with pytest.raises(InvalidFilter):
        Filters(options.months[-1], options.months[0]).validate(options)


def test_month_start_rolls_over_the_year():
    assert queries.month_start("2017-12").isoformat() == "2017-12-01"
    assert queries.month_start("2017-12", months_later=1).isoformat() == "2018-01-01"
