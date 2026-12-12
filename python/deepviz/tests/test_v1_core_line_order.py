"""CORE-2: line and area points are joined in x order when x is numeric or an ISO date."""
from __future__ import annotations

import datetime as dt
import random
from pathlib import Path

import pytest
from deepviz.engines import _geometry, channels, matplotlib_figure, native_spec
from deepviz.models import ChartSpec
from deepviz.normalize import normalize
from deepviz.render import render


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


@pytest.mark.parametrize(("values", "order"), [
    pytest.param([9007199254740993, 9007199254740992, 9007199254740994, 9007199254740993],
                 [1, 0, 3, 2], id="positive-adjacent-integers"),
    pytest.param([-9007199254740992, -9007199254740993, -9007199254740994, -9007199254740993],
                 [2, 1, 3, 0], id="negative-adjacent-integers"),
    pytest.param([9007199254740993, 9007199254740992.0, -9007199254740992, -9007199254740993,
                  -1.25, 0.0, 0, -0.0, 1.5, 9007199254740994.0, 9007199254740992],
                 [3, 2, 4, 5, 6, 7, 8, 1, 10, 0, 9], id="mixed-finite-numbers-and-equal-ties"),
])
@pytest.mark.parametrize("kind", ["line", "area", "scatter", "bubble"])
def test_numeric_x_preserves_integer_precision_and_equal_value_ties(
        values: list[int | float], order: list[int], kind: str) -> None:
    # Casting x to float would collapse adjacent integers beyond 2**53 into false ties.
    rows = [{"x": value, "y": i} for i, value in enumerate(values)]
    rows.insert(1, {"x": None, "y": 99})
    spec = ChartSpec(kind=kind, x="x", y="y", aggregation="none")
    records = normalize(rows, spec).records
    before = [dict(row) for row in records]
    data, notes = _geometry(channels(records, spec), spec)
    expected_order = order if kind in {"line", "area"} else list(range(len(values)))
    expected = [(values[i], i) for i in expected_order]
    assert [(row["_x"], row["_y"]) for row in data] == expected
    assert [type(row["_x"]) for row in data] == [type(x) for x, _ in expected]
    assert notes == ["1 rows without an x value are not drawn."]
    assert records == before
    assert [row["x"] for row in records if row["x"] is not None] == values


@pytest.mark.parametrize("kind", ["line", "area"])
@pytest.mark.parametrize("engine", ["plotly", "vega", "echarts", "antv"])
@pytest.mark.parametrize("sign", [1, -1])
def test_native_numeric_x_keeps_exact_integer_order_and_value_pairing(
        kind: str, engine: str, sign: int) -> None:
    values = ([9007199254740993, 9007199254740992, 9007199254740994] if sign == 1 else
              [-9007199254740992, -9007199254740993, -9007199254740994])
    rows = [{"x": value, "y": i} for i, value in enumerate(values)]
    spec = ChartSpec(kind=kind, x="x", y="y", aggregation="none")
    records = normalize(rows, spec).records
    before = [dict(row) for row in records]
    native, notes, drawn_kind = native_spec(engine, records, spec)
    if engine == "plotly":
        pairs = list(zip(native["data"][0]["x"], native["data"][0]["y"], strict=True))
    elif engine == "vega":
        pairs = [(row["_x"], row["_y"]) for row in native["data"]["values"]]
    elif engine == "echarts":
        pairs = [tuple(point[:2]) for point in native["series"][0]["data"]]
    else:
        mark = native["children"][0] if kind == "line" else native
        pairs = [(row["_x"], row["_y"]) for row in mark["data"]]
    order = [1, 0, 2] if sign == 1 else [2, 1, 0]
    assert pairs == [(values[i], i) for i in order]
    assert all(type(x) is int for x, _ in pairs)
    assert notes == [] and drawn_kind == kind
    assert records == before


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
    [True, False],
])
def test_distinct_text_or_mixed_x_keeps_input_order(values: list) -> None:
    rows = [{"x": value, "y": i} for i, value in enumerate(values)]
    assert _xs(rows) == values


@pytest.mark.parametrize(("values", "order"), [
    (["b", "a", "b", "c", "a"], [0, 2, 1, 4, 3]),
    (["2026-02-01", "n/a", "2026-01-01", "n/a"], [0, 1, 3, 2]),
    ([3, "n/a", 1, 3], [0, 3, 1, 2]),
    ([True, False, True], [0, 2, 1]),
])
@pytest.mark.parametrize("kind", ["line", "area"])
def test_text_x_joins_in_first_appearance_order_and_ties_keep_input_order(
        kind: str, values: list, order: list[int]) -> None:
    # D-032: text x follows its category axis, the order in which categories first appear.
    assert order != sorted(order)
    rows = [{"x": value, "y": i} for i, value in enumerate(values)]
    spec = ChartSpec(kind=kind, x="x", y="y", aggregation="none")
    data, _ = _geometry(channels(rows, spec), spec)
    assert [row["_y"] for row in data] == order


def signups() -> list[dict]:
    """Sign-ups per weekday, exported channel by channel; the Email export has no Monday row."""
    days = {"Email": ["Tue", "Wed", "Thu", "Fri"], "Ads": ["Mon", "Tue", "Wed", "Thu", "Fri"]}
    return [{"weekday": day, "channel": channel, "signups": 40 + 7 * i + (25 if channel == "Ads" else 0)}
            for channel, names in days.items() for i, day in enumerate(names)]


def _series_x(engine: str, records: list[dict], spec: ChartSpec) -> list[list]:
    if engine == "matplotlib":
        fig, _ = matplotlib_figure([(records, spec)])
        return [list(line.get_xdata()) for line in fig.axes[0].lines]
    native, _, _ = native_spec(engine, records, spec)
    if engine == "plotly":
        return [list(trace["x"]) for trace in native["data"]]
    if engine == "echarts":
        return [[point[0] for point in item["data"]] for item in native["series"]]
    return [[row["_x"] for row in child["data"]] for child in native["children"] if child["type"] == "line"]


def _axis_positions(series: list[list]) -> list[list[float]]:
    if all(isinstance(x, (int, float)) for xs in series for x in xs):
        return [[float(x) for x in xs] for xs in series]
    axis = list(dict.fromkeys(str(x) for xs in series for x in xs))
    return [[float(axis.index(str(x))) for x in xs] for xs in series]


@pytest.mark.parametrize("engine", ["matplotlib", "plotly", "echarts", "antv"])
@pytest.mark.parametrize("aggregation", ["sum", "none"])
def test_text_x_series_follow_the_category_axis(engine: str, aggregation: str) -> None:
    spec = ChartSpec(kind="line", x="weekday", y="signups", color="channel", aggregation=aggregation)
    records = normalize(signups(), spec).records
    ads = [row["weekday"] for row in records if row["channel"] == "Ads"]
    axis = list(dict.fromkeys(row["weekday"] for row in records))
    assert [axis.index(day) for day in ads] != sorted(axis.index(day) for day in ads)
    series = _axis_positions(_series_x(engine, records, spec))
    assert sorted(len(xs) for xs in series) == [4, 5]
    assert all(xs == sorted(xs) for xs in series)


@pytest.mark.parametrize("kind", ["bar", "scatter", "radar"])
def test_other_kinds_keep_input_order(kind: str) -> None:
    rows = [{"x": x, "y": i} for i, x in enumerate([3, 1, 2])]
    assert _xs(rows, kind) == [3, 1, 2]


@pytest.mark.parametrize("values", [
    [30, 10, 30, 20],
    ["2026-03-01", "2026-01-01", "2026-03-01", "2026-02-01"],
    ["Mar", "Jan", "Mar", "Feb"],
])
@pytest.mark.parametrize("kind", ["line", "area", "scatter", "bubble"])
@pytest.mark.parametrize("normalized", [False, True])
def test_missing_x_is_not_drawn_or_used_for_axis_order(values: list, kind: str, normalized: bool) -> None:
    # D-035: even a leading absent key must not become an index or a text category.
    rows = [{"y": 90}, {"x": None, "y": 91}, {"x": float("nan"), "y": 92},
            {"x": "", "y": 93}, {"x": " \t ", "y": 94}]
    rows += [{"x": value, "y": i} for i, value in enumerate(values)]
    spec = ChartSpec(kind=kind, x="x", y="y", aggregation="none")
    records = normalize(rows, spec).records if normalized else rows
    before = [dict(row) for row in records]
    data, notes = _geometry(channels(records, spec), spec)
    order = [0, 1, 2, 3] if kind in {"scatter", "bubble"} else (
        [0, 2, 1, 3] if values[0] == "Mar" else [1, 3, 0, 2])
    assert [(row["_x"], row["_y"]) for row in data] == [(values[i], i) for i in order]
    assert notes == ["5 rows without an x value are not drawn."]
    assert records == before


@pytest.mark.parametrize("kind", ["line", "area", "scatter", "bubble"])
def test_missing_x_is_counted_before_missing_y(kind: str) -> None:
    spec = ChartSpec(kind=kind, x="x", y="y", aggregation="none")
    rows = [{"x": None, "y": None}, {"x": 20, "y": None}, {"x": 10, "y": 4}]
    data, notes = _geometry(channels(rows, spec), spec)
    assert notes[0] == "1 rows without an x value are not drawn."
    assert len(notes) == 2 and notes[1].startswith("1 ")
    assert [row["_x"] for row in data] == ([10, 20] if kind in {"line", "area"} else [10])


@pytest.mark.parametrize("engine", ["matplotlib", "plotly", "vega", "echarts", "antv"])
@pytest.mark.parametrize("kind", ["line", "area"])
@pytest.mark.parametrize("temporal", [False, True])
def test_engines_draw_sorted_points_and_preserve_axis_type_with_missing_x(
        engine: str, kind: str, temporal: bool) -> None:
    values = ["2026-03-01", "2026-01-01", "2026-02-01"] if temporal else [30, 10, 20]
    rows = [{"x": values[0], "y": 3}, {"x": None, "y": 9}, {"y": 8},
            {"x": "", "y": 7}, {"x": float("nan"), "y": 6},
            {"x": values[1], "y": 1}, {"x": values[2], "y": 2}]
    spec = ChartSpec(kind=kind, x="x", y="y", aggregation="none")
    records = normalize(rows, spec).records
    if engine == "matplotlib":
        fig, notes = matplotlib_figure([(records, spec)])
        drawn = list(fig.axes[0].lines[0].get_xdata())
        if temporal:
            drawn = [value.date().isoformat() for value in drawn]
    else:
        native, notes, _ = native_spec(engine, records, spec)
        if engine == "plotly":
            drawn = list(native["data"][0]["x"])
        elif engine == "vega":
            drawn = [row["_x"] for row in native["data"]["values"]]
            assert native["encoding"]["x"]["type"] == ("temporal" if temporal else "quantitative")
        elif engine == "echarts":
            drawn = [point[0] for point in native["series"][0]["data"]]
            assert native["xAxis"]["type"] == ("time" if temporal else "value")
        else:
            mark = native["children"][0] if kind == "line" else native
            drawn = [row["_x"] for row in mark["data"]]
            if temporal:
                assert native["scale"]["x"]["type"] == "time"
                drawn = [dt.datetime.fromtimestamp(value / 1000, dt.UTC).date().isoformat()
                         for value in drawn]
    assert drawn == [values[1], values[2], values[0]]
    assert notes == ["4 rows without an x value are not drawn."]


@pytest.mark.parametrize("kind", ["line", "area", "scatter", "bubble"])
def test_all_missing_x_draws_no_points(kind: str) -> None:
    spec = ChartSpec(kind=kind, x="x", y="y", aggregation="none")
    data, notes = _geometry(channels([{"x": None, "y": 1}, {"y": 2}], spec), spec)
    assert data == [] and notes == ["2 rows without an x value are not drawn."]


@pytest.mark.parametrize("engine", ["matplotlib", "plotly", "vega", "echarts", "antv"])
def test_render_reports_missing_x_count_once_without_dropping_manifest_rows(engine: str, tmp_path: Path) -> None:
    rows = [{"x": 30, "y": 1}, {"y": 9}, {"x": None, "y": 8}, {"x": 10, "y": 2}]
    artifact = render(rows, {"kind": "line", "x": "x", "y": "y", "aggregation": "none"}, engine, tmp_path)
    assert artifact.warnings.count("2 rows without an x value are not drawn.") == 1
    assert artifact.input_count == artifact.output_count == 4
