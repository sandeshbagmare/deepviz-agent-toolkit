"""Plotly draws nominal fields on explicit category axes (finding R2-9).

Baseline 76fda119 sets no axis type, so plotly.js autotypes the values: store codes
"010", "001" and "100" become numbers on a linear axis (re-sorted, with gaps), and
"00-04" hour blocks become dates. Nominal strings stay verbatim categories in source
order. Numbers and full ISO dates keep plotly.js' linear and date axes, also when some
x values are missing (None or blank text): missing values do not count toward the choice.
"""
from __future__ import annotations

import pytest
from deepviz.engines import native_spec
from deepviz.models import ChartSpec

CODES = [("010", 182), ("001", 240), ("100", 95)]


def _native(kind: str, rows: list[dict], **fields) -> dict:
    native, _, _ = native_spec("plotly", rows, ChartSpec(kind=kind, aggregation="none", **fields))
    return native


@pytest.mark.parametrize("kind", ["bar", "line", "area", "scatter", "bubble"])
def test_nominal_x_values_are_a_category_axis_in_source_order(kind: str) -> None:
    rows = [{"store": store, "revenue_k": value, "staff": 5} for store, value in CODES]
    native = _native(kind, rows, x="store", y="revenue_k", size="staff" if kind == "bubble" else None)
    assert native["layout"]["xaxis"]["type"] == "category"
    assert native["data"][0]["x"] == ["010", "001", "100"]


@pytest.mark.parametrize("x", [["00-04", "04-08", "08-12"], ["Mon", "Tue", "Wed"]])
def test_hour_blocks_and_names_are_category_axes_for_bars(x: list[str]) -> None:
    native = _native("bar", [{"slot": slot, "n": i + 1} for i, slot in enumerate(x)], x="slot", y="n")
    assert native["layout"]["xaxis"]["type"] == "category"


@pytest.mark.parametrize("kind", ["box", "violin"])
def test_nominal_groups_are_a_category_axis(kind: str) -> None:
    rows = [{"lane": lane, "ms": 10 + i} for i, lane in enumerate(["010", "001"] * 4)]
    assert _native(kind, rows, x="lane", y="ms")["layout"]["xaxis"]["type"] == "category"


def test_funnel_stages_are_a_category_axis() -> None:
    rows = [{"stage": stage, "users": users} for stage, users in [("2024", 900), ("2025", 400), ("2026", 150)]]
    native = _native("funnel", rows, x="stage", y="users")
    assert native["data"][0]["y"] == ["2024", "2025", "2026"]
    assert native["layout"]["yaxis"]["type"] == "category"


def test_radar_spokes_are_categories() -> None:
    rows = [{"skill": skill, "score": score} for skill, score in CODES]
    native = _native("radar", rows, x="skill", y="score")
    assert native["layout"]["polar"]["angularaxis"]["type"] == "category"


def test_numbers_and_iso_dates_keep_linear_and_date_axes() -> None:
    numeric = _native("line", [{"t": t, "v": 2 * t} for t in range(5)], x="t", y="v")
    dates = _native("line", [{"day": f"2026-01-0{d}", "v": d} for d in range(1, 6)], x="day", y="v")
    assert numeric["layout"]["xaxis"].get("type") is None
    assert dates["layout"]["xaxis"].get("type") is None


MISSING = [None, "", "  "]


@pytest.mark.parametrize("missing", MISSING)
@pytest.mark.parametrize("kind", ["bar", "line", "area", "scatter", "bubble", "box", "violin"])
def test_missing_x_values_keep_numbers_on_a_linear_axis(kind: str, missing) -> None:
    rows = [{"lat": lat, "n": n} for lat, n in [(30, 1), (10, 2), (missing, 3), (20, 4)]]
    native = _native(kind, rows, x="lat", y="n", size="n" if kind == "bubble" else None)
    assert native["layout"]["xaxis"].get("type") is None
    assert native["data"][0]["x"] == [30, 10, missing, 20]


@pytest.mark.parametrize("missing", MISSING)
@pytest.mark.parametrize("kind", ["bar", "line", "area", "scatter"])
def test_missing_x_values_keep_iso_dates_on_a_date_axis(kind: str, missing) -> None:
    days = ["2026-01-01", "2026-01-02", missing, "2026-01-05T08:30:00"]
    native = _native(kind, [{"day": day, "v": v} for v, day in enumerate(days)], x="day", y="v")
    assert native["layout"]["xaxis"].get("type") is None


def test_text_with_missing_values_stays_a_category_axis() -> None:
    rows = [{"store": store, "n": n} for n, store in enumerate(["010", None, "", "001"])]
    assert _native("bar", rows, x="store", y="n")["layout"]["xaxis"]["type"] == "category"
