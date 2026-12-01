"""CORE-2: line and area points are joined in x order when x is numeric or an ISO date."""
from __future__ import annotations

import datetime as dt
import random

import pytest
from deepviz.engines import _geometry, channels, matplotlib_figure, native_spec
from deepviz.models import ChartSpec
from deepviz.normalize import normalize


def orders(n: int = 400, seed: int = 7) -> list[dict]:
    """Order events whose dates arrive unsorted, as in an export grouped by another key."""
    rng = random.Random(seed)
    start = dt.date(2026, 1, 1)
    return [
        {
            "date": (start + dt.timedelta(days=rng.randrange(120))).isoformat(),
            "region": ("North", "South", "East", "West")[i % 4],
            "revenue": round(rng.lognormvariate(4, 0.5), 2),
        }
        for i in range(n)
    ]


def _drawn_x(engine: str, records: list[dict], spec: ChartSpec) -> list:
    if engine == "matplotlib":
        fig, _ = matplotlib_figure([(records, spec)])
        return list(fig.axes[0].lines[0].get_xdata())
    native, _, _ = native_spec(engine, records, spec)
    if engine == "plotly":
        return list(native["data"][0]["x"])
    if engine == "echarts":
        return [point[0] for point in native["series"][0]["data"]]
    return [row["_x"] for row in native["children"][0]["data"]]


@pytest.mark.parametrize("engine", ["matplotlib", "plotly", "echarts", "antv"])
@pytest.mark.parametrize("aggregation", ["sum", "none"])
def test_line_points_are_joined_in_date_order(engine: str, aggregation: str) -> None:
    spec = ChartSpec(kind="line", x="date", y="revenue", aggregation=aggregation)
    records = normalize(orders(), spec).records
    assert [row["date"] for row in records] != sorted(row["date"] for row in records)
    xs = _drawn_x(engine, records, spec)
    assert len(xs) == len(records) and xs == sorted(xs)


def _xs(rows: list[dict], kind: str = "line") -> list:
    spec = ChartSpec(kind=kind, x="x", y="y", aggregation="none")
    data, _ = _geometry(channels(rows, spec), spec)
    return [row["_x"] for row in data]


@pytest.mark.parametrize("kind", ["line", "area"])
def test_numeric_x_is_sorted(kind: str) -> None:
    rows = [{"x": x, "y": i} for i, x in enumerate([3, 1, 2.5, 10, -4])]
    assert _xs(rows, kind) == [-4, 1, 2.5, 3, 10]


def test_datetimes_sort_by_instant_across_offsets() -> None:
    stamps = ["2026-01-02T00:30:00+02:00", "2026-01-01T23:00:00Z", "2026-01-01T21:00:00"]
    rows = [{"x": stamp, "y": i} for i, stamp in enumerate(stamps)]
    # 22:30 UTC, then 23:00 UTC; a naive time reads as UTC (21:00).
    assert _xs(rows) == [stamps[2], stamps[0], stamps[1]]


def test_each_series_is_sorted_and_ties_keep_input_order() -> None:
    rows = [
        {"x": "2026-03-01", "y": 1, "s": "a"}, {"x": "2026-01-01", "y": 2, "s": "b"},
        {"x": "2026-02-01", "y": 3, "s": "a"}, {"x": "2026-01-01", "y": 4, "s": "a"},
    ]
    spec = ChartSpec(kind="line", x="x", y="y", color="s", aggregation="none")
    data, _ = _geometry(channels(rows, spec), spec)
    assert [(row["_color"], row["_x"], row["_y"]) for row in data] == [
        ("b", "2026-01-01", 2), ("a", "2026-01-01", 4), ("a", "2026-02-01", 3), ("a", "2026-03-01", 1),
    ]


@pytest.mark.parametrize("values", [
    ["Mar", "Jan", "Feb"],
    ["2026-02-01", "n/a", "2026-01-01"],
    [3, None, 1],
    [True, False, True],
])
def test_categorical_or_incomplete_x_keeps_input_order(values: list) -> None:
    rows = [{"x": value, "y": i} for i, value in enumerate(values)]
    assert _xs(rows) == values


@pytest.mark.parametrize("kind", ["bar", "scatter", "radar"])
def test_other_kinds_keep_input_order(kind: str) -> None:
    rows = [{"x": x, "y": i} for i, x in enumerate([3, 1, 2])]
    assert _xs(rows, kind) == [3, 1, 2]
