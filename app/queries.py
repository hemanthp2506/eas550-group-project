"""The dashboard's queries and the checks on every filter value.

The SQL lives in sql/dashboard/ as plain files (linted in CI like the rest of sql/). Filter
values never become part of the SQL text: they are sent separately as bound parameters
(`:name`), and are first checked against the values PostgreSQL returned for the filter lists.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd

SQL_DIR = Path(__file__).resolve().parents[1] / "sql" / "dashboard"
QUERY_NAMES = ("filter_options", "headline", "q1_category_revenue_by_month", "q2_delivery_by_state")
SQL = {name: (SQL_DIR / f"{name}.sql").read_text(encoding="utf-8") for name in QUERY_NAMES}

MONTH_PATTERN = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
TOP_N_RANGE = (3, 12)
MIN_ORDERS_RANGE = (1, 200)
# Months at the edges of the data hold only a handful of orders, so the default period is
# the stretch with complete monthly data (if the loaded data covers it).
DEFAULT_PERIOD = ("2017-01", "2018-08")


class InvalidFilter(ValueError):
    """A filter value that is not one of the allowed values; the message is safe to show."""


@dataclass(frozen=True)
class FilterOptions:
    """The allowed filter values, as returned by PostgreSQL."""

    months: tuple[str, ...]
    states: tuple[str, ...]
    categories: tuple[str, ...]

    @classmethod
    def from_rows(cls, rows: pd.DataFrame) -> FilterOptions:
        def values(kind: str) -> tuple[str, ...]:
            return tuple(sorted(rows.loc[rows["filter_name"] == kind, "filter_value"].dropna()))

        return cls(months=values("month"), states=values("state"), categories=values("category"))

    def default_period(self) -> tuple[str, str]:
        first, last = DEFAULT_PERIOD
        if first in self.months and last in self.months:
            return first, last
        return self.months[0], self.months[-1]


@dataclass(frozen=True)
class Filters:
    """One selection on the page. Empty states or categories mean "all"."""

    first_month: str
    last_month: str
    states: tuple[str, ...] = ()
    categories: tuple[str, ...] = ()
    top_n: int = 8
    min_orders: int = 20

    def validate(self, options: FilterOptions) -> None:
        for month in (self.first_month, self.last_month):
            if not MONTH_PATTERN.match(month) or month not in options.months:
                raise InvalidFilter("Choose months from the list.")
        if self.first_month > self.last_month:
            raise InvalidFilter("The first month must not be after the last month.")
        if len(set(self.states)) != len(self.states) or not set(self.states) <= set(options.states):
            raise InvalidFilter("Choose customer states from the list.")
        if (len(set(self.categories)) != len(self.categories)
                or not set(self.categories) <= set(options.categories)):
            raise InvalidFilter("Choose product categories from the list.")
        if not _within(self.top_n, TOP_N_RANGE):
            raise InvalidFilter(f"Top categories must be between {TOP_N_RANGE[0]} and {TOP_N_RANGE[1]}.")
        if not _within(self.min_orders, MIN_ORDERS_RANGE):
            raise InvalidFilter("The minimum number of orders per state must be between "
                                f"{MIN_ORDERS_RANGE[0]} and {MIN_ORDERS_RANGE[1]}.")

    def selection_params(self) -> dict:
        """The bound parameters shared by every query on the page."""
        return {
            "first_day": month_start(self.first_month),
            "end_day": month_start(self.last_month, months_later=1),  # exclusive
            "all_states": not self.states,
            "states": list(self.states),
            "all_categories": not self.categories,
            "categories": list(self.categories),
        }

    def params_for(self, query: str) -> dict:
        params = self.selection_params()
        if query == "q1_category_revenue_by_month":
            params["top_n"] = self.top_n
        elif query == "q2_delivery_by_state":
            params["min_orders"] = self.min_orders
        return params


def month_start(month: str, months_later: int = 0) -> date:
    """First day of a 'YYYY-MM' month, optionally a number of months later."""
    year, number = (int(part) for part in month.split("-"))
    index = year * 12 + number - 1 + months_later
    return date(index // 12, index % 12 + 1, 1)


def _within(value: object, bounds: tuple[int, int]) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and bounds[0] <= value <= bounds[1]
