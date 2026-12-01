"""The ECharts gauge prints a rounded value (DASH finding, P2).

Baseline 76fda119 passes the mapped y value through unchanged, so a mean CPU of
64.26633333333334 prints every digit over the dial. The gauge value is rounded to one decimal (two significant digits below 1) and takes the
theme text color (ECharts' default gray is about 1.6:1 on the dark background); the exact
value stays in the manifest records and the View data table.
"""
from __future__ import annotations

import pytest
from deepviz.engines import native_spec
from deepviz.models import ChartSpec


def _gauge_value(value: float) -> float:
    native, _, _ = native_spec("echarts", [{"metric": "CPU", "cpu_pct": value}],
                               ChartSpec(kind="gauge", x="metric", y="cpu_pct"))
    series, = native["series"]
    assert (series["min"], series["max"]) == (0, 100)
    point, = series["data"]
    return point["value"]


def test_long_mean_is_rounded_to_one_decimal() -> None:
    assert _gauge_value(64.26633333333334) == 64.3


@pytest.mark.parametrize(("raw", "shown"), [(72.5, 72.5), (100, 100), (1234.56, 1234.6), (0, 0),
                                            (0.73456, 0.73), (-3.14159, -3.1)])
def test_gauge_values_keep_their_magnitude(raw: float, shown: float) -> None:
    assert _gauge_value(raw) == shown


@pytest.mark.parametrize(("theme", "color"), [("light", "#202938"), ("dark", "#edf1f7")])
def test_gauge_value_uses_the_theme_text_color(theme: str, color: str) -> None:
    native, _, _ = native_spec("echarts", [{"metric": "CPU", "cpu_pct": 72.5}],
                               ChartSpec(kind="gauge", x="metric", y="cpu_pct", theme=theme))
    assert native["series"][0]["detail"]["color"] == color


@pytest.mark.parametrize(("width", "height", "size"), [(900, 520, 30), (240, 320, 20), (440, 200, 17)])
def test_gauge_value_shrinks_with_the_chart_so_it_clears_the_scale(width: int, height: int, size: int) -> None:
    native, _, _ = native_spec("echarts", [{"metric": "CPU", "cpu_pct": 64.26633333333334}],
                               ChartSpec(kind="gauge", x="metric", y="cpu_pct", width=width, height=height))
    assert native["series"][0]["detail"]["fontSize"] == size
