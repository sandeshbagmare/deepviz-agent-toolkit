"""CORE Wave 1 reproductions of data-shaping findings (V2/D-008, V5, CORE-1, CORE-2, CORE-4, CORE-8, D-006).

These tests describe the target behavior. Red ones stay on branch v1/core/wave1 until each fix lands
(IMPL-wave1 rule 6). Passing ones pin rulings that already hold (D-007 funnel order, explicit Path input).
"""
from __future__ import annotations

import datetime as dt
import math
import random

import pytest
from deepviz.engines import _boxes, _geometry, _heatmap, _histogram, channels, matplotlib_figure, native_spec
from deepviz.models import ChartSpec
from deepviz.normalize import normalize

ENGINES = ("matplotlib", "plotly", "vega", "echarts", "antv")
REGIONS = ("North", "South", "East", "West")
FUNNEL = [{"stage": s, "users": u} for s, u in (("Visit", 5000), ("Signup", 1800), ("Trial", 700), ("Paid", 240))]


def orders(n: int = 400, seed: int = 7) -> list[dict]:
    """Order events with unsorted dates, skewed latency and an integer identifier."""
    rng = random.Random(seed)
    start = dt.date(2026, 1, 1)
    rows = []
    for i in range(n):
        k = rng.choices(range(4), weights=[4, 3, 2, 1])[0]
        latency = rng.gammavariate(2 + k, 25) * (5 if rng.random() < .02 else 1)
        rows.append({
            "order_id": i + 1,
            "date": (start + dt.timedelta(days=rng.randrange(120))).isoformat(),
            "hour": rng.randrange(24),
            "region": REGIONS[k],
            "revenue": round(rng.lognormvariate(4 + .25 * k, .5), 2),
            "latency_ms": round(latency, 1),
        })
    return rows


def prepared(rows: list, spec: ChartSpec) -> tuple[list[dict], tuple[list[dict], list[str]]]:
    records = normalize(rows, spec).records
    return records, _geometry(channels(records, spec), spec)


def _titles(engine: str, records: list[dict], spec: ChartSpec) -> tuple[str, str]:
    if engine == "matplotlib":
        fig, _ = matplotlib_figure([(records, spec)])
        return fig.axes[0].get_xlabel(), fig.axes[0].get_ylabel()
    native, _, _ = native_spec(engine, records, spec)
    if engine == "plotly":
        return native["layout"]["xaxis"]["title"]["text"], native["layout"]["yaxis"]["title"]["text"]
    if engine == "vega":
        return native["encoding"]["x"]["title"], native["encoding"]["y"]["title"]
    if engine == "echarts":
        return native["xAxis"]["name"], native["yAxis"]["name"]
    return native["axis"]["x"]["title"], native["axis"]["y"]["title"]


TITLE_CASES = {
    "count-without-y": ("orders", {"kind": "bar", "x": "region", "aggregation": "count"}, ("Region", "Count")),
    "count-with-y": ("orders", {"kind": "bar", "x": "region", "y": "revenue", "aggregation": "count"},
                     ("Region", "Count")),
    "auto-sum": ("orders", {"kind": "bar", "x": "region", "y": "revenue"}, ("Region", "Sum of revenue")),
    "mean": ("orders", {"kind": "bar", "x": "region", "y": "latency_ms", "aggregation": "mean"},
             ("Region", "Mean of latency ms")),
    "max": ("orders", {"kind": "bar", "x": "region", "y": "latency_ms", "aggregation": "max"},
            ("Region", "Max of latency ms")),
    "unaggregated-line": ("orders", {"kind": "line", "x": "date", "y": "revenue", "aggregation": "none"},
                          ("Date", "Revenue")),
    "sampled-line": ("orders", {"kind": "line", "x": "date", "y": "revenue", "aggregation": "sample",
                                "max_points": 50}, ("Date", "Revenue")),
    "histogram": ("orders", {"kind": "histogram", "x": "latency_ms"}, ("Latency ms", "Count")),
    "inferred-fields": ("funnel", {"kind": "bar"}, ("Stage", "Sum of users")),
}


@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("case", TITLE_CASES)
def test_v2_axis_titles_follow_d008(engine: str, case: str) -> None:
    source, fields, expected = TITLE_CASES[case]
    spec = ChartSpec(**fields)
    records = normalize(orders() if source == "orders" else FUNNEL, spec).records
    assert _titles(engine, records, spec) == expected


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


@pytest.mark.parametrize("engine", ("matplotlib", "plotly", "echarts", "antv"))
@pytest.mark.parametrize("aggregation", ("sum", "none"))
def test_core2_line_points_are_joined_in_x_order(engine: str, aggregation: str) -> None:
    spec = ChartSpec(kind="line", x="date", y="revenue", aggregation=aggregation)
    records = normalize(orders(), spec).records
    xs = _drawn_x(engine, records, spec)
    assert xs == sorted(xs)


def test_core1_heatmap_numeric_axis_runs_in_numeric_order() -> None:
    spec = ChartSpec(kind="heatmap", x="hour", y="region")
    records, (data, _) = prepared(orders(), spec)
    xs, _, _ = _heatmap(data)
    assert xs == [str(hour) for hour in sorted({row["hour"] for row in records})]


def test_core4_box_summary_has_tukey_whiskers_and_outliers() -> None:
    values = [10, 12, 13, 14, 15, 16, 18, 100]
    box = _boxes([{"_x": "A", "_y": value, "_color": "Series"} for value in values])[0]
    assert box["stats"] == [10.0, 12.75, 14.5, 16.5, 100.0]
    assert box.get("whiskers") == [10.0, 18.0]
    assert box.get("outliers") == [100.0]


def test_v5_histogram_bins_have_round_edges_and_range_labels() -> None:
    spec = ChartSpec(kind="histogram", x="latency_ms")
    records, (data, _) = prepared(orders(), spec)
    bins = _histogram(data)
    values = [row["latency_ms"] for row in records]
    edges = [item["_left"] for item in bins] + [bins[-1]["_right"]]
    step = edges[1] - edges[0]
    mantissa = step / 10 ** math.floor(math.log10(step))
    assert sum(item["_y"] for item in bins) == len(values)
    assert len(bins) <= 20 and edges[0] <= min(values) and edges[-1] >= max(values)
    assert any(math.isclose(mantissa, nice) for nice in (1, 2, 2.5, 5)), edges[:3]
    assert all(math.isclose(edge / step, round(edge / step), abs_tol=1e-9) for edge in edges), edges[:3]
    assert bins[0].get("_label") == f"{edges[0]:g}–{edges[1]:g}"


def test_core8_heatmap_duplicate_cells_are_disclosed() -> None:
    rows = [{"x": "a", "y": "p", "v": 1}, {"x": "a", "y": "p", "v": 5}, {"x": "b", "y": "p", "v": 2}]
    spec = ChartSpec(kind="heatmap", x="x", y="y", color="v", aggregation="none")
    _, (_, notes) = prepared(rows, spec)
    assert any("duplicate" in note.lower() for note in notes), notes


@pytest.mark.parametrize("name", ["sales.csv", "sales,2026.csv", "nested/orders.jsonl"])
def test_d006_path_like_string_names_the_explicit_file_form(tmp_path, name: str) -> None:
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("region,revenue\nNorth,10\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"pathlib\.Path"):
        normalize(str(path), ChartSpec(kind="table"))


def test_d006_path_object_reads_the_file(tmp_path) -> None:
    path = tmp_path / "sales,2026.csv"
    path.write_text("region,revenue\nNorth,10\nSouth,20\n", encoding="utf-8")
    records = normalize(path, ChartSpec(kind="bar", x="region", y="revenue")).records
    assert records == [{"region": "North", "revenue": 10}, {"region": "South", "revenue": 20}]


@pytest.mark.parametrize("engine", ENGINES)
def test_d007_funnel_keeps_input_stage_order(engine: str) -> None:
    spec = ChartSpec(kind="funnel", x="stage", y="users")
    records = normalize(FUNNEL, spec).records
    order = [row["stage"] for row in FUNNEL]
    if engine == "matplotlib":
        fig, _ = matplotlib_figure([(records, spec)])
        assert [label.get_text() for label in fig.axes[0].get_yticklabels()] == order
        return
    native, _, _ = native_spec(engine, records, spec)
    if engine == "plotly":
        assert native["data"][0]["y"] == order
    elif engine == "echarts":
        series = native["series"][0]
        assert [item["name"] for item in series["data"]] == order and series["sort"] == "none"
    elif engine == "vega":
        assert [row["_x"] for row in native["data"]["values"]] == order
        assert native["encoding"]["y"]["sort"] is None
    else:
        assert [row["_x"] for row in native["data"]] == order
