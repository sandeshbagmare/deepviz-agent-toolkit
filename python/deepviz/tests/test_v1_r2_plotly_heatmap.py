"""Plotly heatmaps are native grids (PLAYBOOK 7.2, finding R2-1).

Baseline 76fda119 emits fixed 22 px square scatter markers: a dot matrix with gaps at
900 px, overlapping (unreadable) cells at 240 px, and no fallback warning. A dense grid
must be one native ``heatmap`` trace on category axes, matching the ECharts heatmap series.
"""
from __future__ import annotations

from deepviz.engines import native_spec
from deepviz.models import ChartSpec

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _rows() -> list[dict]:
    return [{"hour": hour, "day": day, "requests": 10 * hour + index}
            for index, day in enumerate(DAYS) for hour in range(24)]


def _native(rows: list[dict], **fields) -> dict:
    native, _, kind = native_spec("plotly", rows, ChartSpec(kind="heatmap", aggregation="none", **fields))
    assert kind == "heatmap"
    return native


def _cells(trace: dict) -> dict:
    return {(x, y): z for y, row in zip(trace["y"], trace["z"], strict=True)
            for x, z in zip(trace["x"], row, strict=True) if z is not None}


def test_dense_grid_is_one_native_heatmap_trace_with_every_cell() -> None:
    rows = _rows()
    native = _native(rows, x="hour", y="day", color="requests")
    trace, = native["data"]
    assert trace["type"] == "heatmap"
    assert trace["x"] == [str(hour) for hour in range(24)]
    assert trace["y"] == DAYS
    assert _cells(trace) == {(str(row["hour"]), row["day"]): row["requests"] for row in rows}


def test_grid_axes_are_categories_so_labels_stay_verbatim_and_in_source_order() -> None:
    rows = [{"bucket": bucket, "zone": zone, "load": value}
            for value, (bucket, zone) in enumerate([("010", "b"), ("001", "b"), ("010", "a"), ("001", "a")])]
    native = _native(rows, x="bucket", y="zone", color="load")
    trace, = native["data"]
    assert (trace["x"], trace["y"]) == (["010", "001"], ["b", "a"])
    assert native["layout"]["xaxis"]["type"] == native["layout"]["yaxis"]["type"] == "category"


def test_unobserved_cells_stay_empty_and_inert() -> None:
    rows = [row for row in _rows() if (row["hour"], row["day"]) != (3, "Wed")]
    trace, = _native(rows, x="hour", y="day", color="requests")["data"]
    assert trace["z"][DAYS.index("Wed")][3] is None
    assert trace["hoverongaps"] is False


def test_color_scale_is_perceptually_ordered_and_names_the_measure() -> None:
    trace, = _native(_rows(), x="hour", y="day", color="requests")["data"]
    assert trace["colorscale"] == "Viridis"
    assert trace["colorbar"]["title"]["text"] == "requests"
