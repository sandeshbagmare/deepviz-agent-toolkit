"""ECharts keeps value and time axes when some x values are missing (finding R2-10).

Main decides the x axis of line and area charts from every x value, so one ``None`` or
blank value turns numbers or ISO dates into a category axis: the points are evenly
spaced in data order and the axis shows a literal "None" label. Only present x values
(not None, not blank text) take part in the choice, as in the Plotly engine, and the
missing ones stay gaps.
"""
from __future__ import annotations

import pytest
from deepviz.engines import native_spec
from deepviz.models import ChartSpec

MISSING = [None, "", "  "]


def _native(kind: str, xs: list) -> dict:
    rows = [{"x": x, "n": n} for n, x in enumerate(xs, 1)]
    native, _, _ = native_spec("echarts", rows, ChartSpec(kind=kind, x="x", y="n", aggregation="none"))
    return native


@pytest.mark.parametrize("missing", MISSING)
@pytest.mark.parametrize("kind", ["line", "area"])
def test_numbers_with_a_missing_x_value_keep_a_value_axis(kind: str, missing) -> None:
    native = _native(kind, [30, 10, missing, 20])
    assert native["xAxis"]["type"] == "value"
    assert [point[0] for point in native["series"][0]["data"]] == [30, 10, None, 20]


@pytest.mark.parametrize("missing", MISSING)
@pytest.mark.parametrize("kind", ["line", "area"])
def test_iso_dates_with_a_missing_x_value_keep_a_time_axis(kind: str, missing) -> None:
    native = _native(kind, ["2026-01-01", "2026-01-02", missing, "2026-01-05T08:30:00"])
    assert native["xAxis"]["type"] == "time"
    assert [point[0] for point in native["series"][0]["data"]][2] is None


@pytest.mark.parametrize("kind", ["line", "bar"])
def test_text_with_missing_values_stays_a_category_axis(kind: str) -> None:
    assert _native(kind, ["North", None, "", "South"])["xAxis"]["type"] == "category"


def test_bars_keep_a_category_axis_for_numbers() -> None:
    assert _native("bar", [2024, 2025, None, 2026])["xAxis"]["type"] == "category"


@pytest.mark.parametrize("xs", [[100, 200, None, 5500], ["2026-01-05", None, "2026-02-27"]])
def test_value_and_time_axes_hide_overlapping_labels(xs: list) -> None:
    # At 240 px ECharts' default ticks overprint ("0 1,0002,000..."); hidden overlaps keep the rest readable.
    assert _native("line", xs)["xAxis"]["axisLabel"] == {"hideOverlap": True}
