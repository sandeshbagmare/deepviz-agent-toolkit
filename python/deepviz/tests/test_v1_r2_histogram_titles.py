"""Histogram axes name what they show: the binned field and the bin count (finding R2-2).

Baseline 76fda119: the Plotly histogram titled its count axis "Value" (and its bin axis
"Category" when the spec maps only ``y``); the ECharts bin axis was blank in that case.
"""
from __future__ import annotations

import pytest
from deepviz.engines import native_spec
from deepviz.models import ChartSpec

LATENCIES = [{"service": "auth", "latency_ms": value}
             for value in (42.0, 57.5, 61.0, 88.25, 90.0, 133.0, 140.5, 151.0, 210.0)]
FIELDS = [{"x": "latency_ms"}, {"y": "latency_ms"}, {"x": "service", "y": "latency_ms"}]


def _titles(engine: str, fields: dict) -> tuple[str, str]:
    native, _, kind = native_spec(engine, LATENCIES, ChartSpec(kind="histogram", aggregation="none", **fields))
    assert kind == "histogram"
    if engine == "plotly":
        return native["layout"]["xaxis"]["title"]["text"], native["layout"]["yaxis"]["title"]["text"]
    return native["xAxis"]["name"], native["yAxis"]["name"]


@pytest.mark.parametrize("engine", ["plotly", "echarts"])
@pytest.mark.parametrize("fields", FIELDS, ids=["x", "y-only", "categorical-x"])
def test_histogram_axis_titles_name_the_binned_field_and_count(engine: str, fields: dict) -> None:
    assert _titles(engine, fields) == ("latency_ms", "count")


def test_histogram_bar_heights_are_the_counts_the_axis_names() -> None:
    native, _, _ = native_spec("plotly", LATENCIES, ChartSpec(kind="histogram", x="latency_ms", aggregation="none"))
    trace, = native["data"]
    assert sum(trace["y"]) == len(LATENCIES)
    assert all(isinstance(count, int) for count in trace["y"])
