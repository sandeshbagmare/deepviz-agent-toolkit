"""Plotly heatmaps are native grids on category axes (D-011, findings R2-1 and R2-9).

Baseline 76fda119 draws fixed 22 px square scatter markers: a dot matrix with gaps at
900 px and overlapping cells at 240 px. plotly.js also autotypes the cell labels, so
hour blocks such as "00-04" become a date axis. A heatmap is one native ``heatmap``
trace over the cells ``_heatmap`` produces, on category axes in source order; missing
cells stay empty. Sparse grids use Plotly's column form (x, y and z as 1-D lists over the
observed cells), so the payload grows with the cells, not with the full grid. D-033
caps native grids at 1,000,000 cells; larger sparse grids use disclosed markers.
"""
from __future__ import annotations

import json

from deepviz.engines import native_spec
from deepviz.models import ChartSpec

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
BLOCKS = ["00-04", "04-08", "08-12", "12-16", "16-20", "20-24"]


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


def test_hour_blocks_stay_category_labels_instead_of_dates() -> None:
    rows = [{"block": block, "day": day, "requests": 100 + 10 * d + b}
            for d, day in enumerate(DAYS) for b, block in enumerate(BLOCKS)]
    native = _native(rows, x="block", y="day", color="requests")
    trace, = native["data"]
    assert (trace["x"], trace["y"]) == (BLOCKS, DAYS)
    assert native["layout"]["xaxis"]["type"] == "category"


def test_unobserved_cells_stay_empty_and_inert() -> None:
    rows = [row for row in _rows() if (row["hour"], row["day"]) != (3, "Wed")]
    trace, = _native(rows, x="hour", y="day", color="requests")["data"]
    assert trace["z"][DAYS.index("Wed")][3] is None
    assert trace["hoverongaps"] is False


def test_color_scale_is_perceptually_ordered_and_names_the_measure() -> None:
    trace, = _native(_rows(), x="hour", y="day", color="requests")["data"]
    assert trace["colorscale"] == "Viridis"
    assert trace["colorbar"]["title"]["text"] == "requests"


def test_sparse_grid_uses_column_form_bounded_by_the_observed_cells() -> None:
    rows = [{"day": f"day-{i}", "team": f"team-{i}", "sales": i} for i in range(900)]
    native = _native(rows, x="day", y="team", color="sales")
    trace, = native["data"]
    assert trace["type"] == "heatmap" and trace["hoverongaps"] is False
    assert list(zip(trace["x"], trace["y"], trace["z"], strict=True)) == [
        (f"day-{i}", f"team-{i}", i) for i in range(900)]
    assert (trace["colorscale"], trace["colorbar"]["title"]["text"]) == ("Viridis", "sales")
    assert native["layout"]["xaxis"]["type"] == native["layout"]["yaxis"]["type"] == "category"
    assert len(json.dumps(native)) < 150_000
