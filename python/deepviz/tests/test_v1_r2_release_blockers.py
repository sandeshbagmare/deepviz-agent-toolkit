"""R2 release blockers for Plotly and ECharts native specifications."""
from __future__ import annotations

import pytest

from deepviz.engines import ECHARTS_URL, PALETTE, browser_html, native_spec
from deepviz.models import ChartSpec

RADAR_ROWS = [
    {"metric": metric, "product": product, "score": score}
    for product, scores in (
        ("Aero 14", [88, 72, 90, 81, 70, 64]),
        ("Nimbus 15", [76, 90, 68, 74, 86, 84]),
    )
    for metric, score in zip(
        ["Performance", "Battery life", "Display", "Keyboard", "Portability", "Value"], scores, strict=True,
    )
]


@pytest.mark.parametrize("engine", ["plotly", "echarts"])
def test_colored_radar_has_one_closed_series_per_product(engine: str) -> None:
    native, _, _ = native_spec(engine, RADAR_ROWS, ChartSpec(
        kind="radar", x="metric", y="score", color="product", aggregation="none",
    ))
    expected = {
        "Aero 14": [88, 72, 90, 81, 70, 64],
        "Nimbus 15": [76, 90, 68, 74, 86, 84],
    }

    if engine == "plotly":
        traces = native["data"]
        assert native["layout"]["showlegend"] is True
        assert [trace["name"] for trace in traces] == list(expected)
        for trace in traces:
            assert trace["theta"] == [
                "Performance", "Battery life", "Display", "Keyboard", "Portability", "Value", "Performance",
            ]
            assert trace["r"] == expected[trace["name"]] + expected[trace["name"]][:1]
            assert trace["fill"] == "toself"
            assert trace["line"]["color"] == PALETTE[list(expected).index(trace["name"])]
    else:
        assert [item["name"] for item in native["radar"]["indicator"]] == [
            "Performance", "Battery life", "Display", "Keyboard", "Portability", "Value",
        ]
        series = native["series"]
        assert len(series) == 2
        assert [item["name"] for item in series] == list(expected)
        for j, item in enumerate(series):
            assert item["data"][0]["value"] == expected[item["name"]]
            assert item["lineStyle"]["color"] == PALETTE[j]
            assert item["areaStyle"]["color"] == PALETTE[j]


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_plotly_radar_polar_surface_and_grid_follow_theme(theme: str) -> None:
    native, _, _ = native_spec("plotly", RADAR_ROWS, ChartSpec(
        kind="radar", x="metric", y="score", color="product", theme=theme, aggregation="none",
    ))
    polar = native["layout"]["polar"]
    assert polar["bgcolor"] == native["layout"]["plot_bgcolor"]
    assert polar["radialaxis"]["gridcolor"]
    assert polar["angularaxis"]["gridcolor"]


def test_plotly_geo_color_groups_keep_coordinates_and_legend() -> None:
    rows = [
        {"station": "London", "longitude": -0.13, "latitude": 51.51, "continent": "Europe"},
        {"station": "Lima", "longitude": -77.04, "latitude": -12.05, "continent": "South America"},
        {"station": "Perth", "longitude": 115.86, "latitude": -31.95, "continent": "Oceania"},
    ]
    native, _, _ = native_spec("plotly", rows, ChartSpec(
        kind="geo", x="longitude", y="latitude", color="continent", aggregation="none",
    ))
    assert native["layout"]["showlegend"] is True
    assert [trace["name"] for trace in native["data"]] == ["Europe", "South America", "Oceania"]
    assert [trace["x"] for trace in native["data"]] == [[-0.13], [-77.04], [115.86]]
    assert [trace["y"] for trace in native["data"]] == [[51.51], [-12.05], [-31.95]]
    assert len({trace["marker"]["color"] for trace in native["data"]}) == 3


@pytest.mark.parametrize("engine", ["plotly", "echarts"])
def test_grouped_areas_keep_source_values_order_and_colored_outlines(engine: str) -> None:
    rows = [
        {"date": "2026-09-01", "source": "Solar", "kwh": 18},
        {"date": "2026-09-01", "source": "Grid", "kwh": 29},
        {"date": "2026-09-02", "source": "Solar", "kwh": 19},
        {"date": "2026-09-02", "source": "Grid", "kwh": 28},
    ]
    native, _, _ = native_spec(engine, rows, ChartSpec(
        kind="area", x="date", y="kwh", color="source", aggregation="none",
    ))

    if engine == "plotly":
        traces = native["data"]
        assert native["layout"]["showlegend"] is True
        assert [trace["name"] for trace in traces] == ["Solar", "Grid"]
        assert [trace["x"] for trace in traces] == [
            ["2026-09-01", "2026-09-02"], ["2026-09-01", "2026-09-02"],
        ]
        assert [trace["y"] for trace in traces] == [[18, 19], [29, 28]]
        for trace in traces:
            assert trace["fill"] == "tozeroy"
            assert trace["line"]["dash"] == "solid"
            assert trace["line"]["color"] == trace["marker"]["color"]
            assert trace["fillcolor"].startswith("rgba(")
    else:
        assert native["legend"]["show"] is True
        series = native["series"]
        assert [item["name"] for item in series] == ["Solar", "Grid"]
        assert [item["data"] for item in series] == [
            [["2026-09-01", 18], ["2026-09-02", 19]],
            [["2026-09-01", 29], ["2026-09-02", 28]],
        ]
        for item in series:
            assert "stack" not in item
            assert item["lineStyle"]["type"] == "solid"
            assert item["lineStyle"]["color"] == item["areaStyle"]["color"]
            assert 0 < item["areaStyle"]["opacity"] < 0.5


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [900, 240])
def test_echarts_theme_ticks_and_legend_title_spacing(theme: str, width: int) -> None:
    spec = ChartSpec(kind="line", title="Sessions by platform", x="week", y="sessions", color="platform",
                     theme=theme, width=width, height=320, aggregation="none")
    rows = [{"week": "W1", "sessions": 12, "platform": "web"},
            {"week": "W1", "sessions": 8, "platform": "mobile"}]
    native, _, _ = native_spec("echarts", rows, spec)
    foreground = native["textStyle"]["color"]
    assert native["title"]["textStyle"]["color"] == foreground
    assert native["legend"]["textStyle"]["color"] == foreground
    assert native["xAxis"]["axisLabel"]["color"] == foreground
    assert native["yAxis"]["axisLabel"]["color"] == foreground
    assert native["legend"]["top"] < native["grid"]["top"]
    assert native["legend"]["left"] > native["grid"]["left"]
    assert native["legend"]["type"] == "scroll"


def test_echarts_runtime_html_uses_the_reviewed_url_pin() -> None:
    spec = ChartSpec(kind="bar", title="Runtime pin", x="label", y="amount")
    html = browser_html("echarts", [{}], [spec], spec)
    assert ECHARTS_URL == "https://cdn.jsdelivr.net/npm/echarts@6.1.0/dist/echarts.min.js"
    assert html.count(ECHARTS_URL) == 1
