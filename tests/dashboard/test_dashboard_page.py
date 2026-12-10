"""The dashboard page itself, run headlessly with Streamlit's AppTest."""

from __future__ import annotations

from pathlib import Path

import pytest
import streamlit as st
from sqlalchemy import text
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[2] / "app" / "streamlit_app.py")


@pytest.fixture(autouse=True)
def empty_caches():
    st.cache_data.clear()
    st.cache_resource.clear()
    yield
    st.cache_data.clear()
    st.cache_resource.clear()


def start(app_engine) -> AppTest:
    page = AppTest.from_file(APP, default_timeout=60)
    page.run()
    assert not page.exception, [e.value for e in page.exception]
    return page


def metric(page: AppTest, label: str) -> str:
    return next(m.value for m in page.metric if m.label == label)


def test_page_shows_both_questions_and_the_headline_numbers(app_engine):
    page = start(app_engine)
    assert not page.error
    assert [m.label for m in page.metric] == [
        "Orders", "Units sold", "Item revenue (BRL)", "Average days to deliver", "Delivered late"]
    assert [s.value[:3] for s in page.subheader] == ["Q1.", "Q2."]
    assert any("queried PostgreSQL" in c.value for c in page.caption)


def test_changing_a_filter_changes_the_numbers(app_engine, options):
    page = start(app_engine)
    before = metric(page, "Orders")
    page.multiselect(key="states").set_value([options.states[0]]).run()
    assert not page.exception
    assert metric(page, "Orders") != before


def test_second_view_is_served_from_the_cache(app_engine):
    page = start(app_engine)
    page.run()
    assert any("reused from the cache" in c.value for c in page.caption)


def test_empty_selection_says_so(app_engine, owner_engine):
    with owner_engine.connect() as conn:
        month, state = conn.execute(text("""
            SELECT d.year_month, c.state
            FROM (SELECT DISTINCT year_month FROM analytics.dim_dates) AS d
            CROSS JOIN (SELECT DISTINCT state FROM analytics.dim_customers) AS c
            WHERE NOT EXISTS (
                SELECT 1 FROM analytics.fct_order_items AS f
                INNER JOIN analytics.dim_customers AS fc ON f.customer_id = fc.customer_id
                WHERE fc.state = c.state AND to_char(f.purchase_date, 'YYYY-MM') = d.year_month)
            ORDER BY 1, 2 LIMIT 1""")).one()
    page = start(app_engine)
    page.select_slider(key="period").set_range(month, month)
    page.multiselect(key="states").set_value([state]).run()
    assert not page.exception
    assert any("No orders match these filters" in i.value for i in page.info)


def test_unreachable_database_shows_a_short_message(monkeypatch):
    monkeypatch.setenv("APP_DATABASE_URL", "postgresql://olist_app:wrong@127.0.0.1:9/olist")
    page = AppTest.from_file(APP, default_timeout=60)
    page.run()
    assert not page.exception
    assert [e.value for e in page.error] == [
        "The database could not be reached. It may be waking up after being idle; wait a few "
        "seconds and press Refresh data."]
