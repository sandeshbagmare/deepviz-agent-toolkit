"""ECharts options use DASH's design tokens from #94 (findings V14, V15 and Q1-17).

Before this change `_echarts` colored only the title, the legend and the global text. ECharts
drew axis tick labels, radar indicator names and gauge scale labels in its own gray #54555a,
about 2.3:1 against the dark surface #171b26 (V14); axis and split lines in its light-theme
grays, which glare on dark; radar split areas as light bands; box bodies filled white on dark
(Q1-17); and heatmaps in its default visual map instead of the shared sequential ramp (V15).
Labels now take the muted token (at least 4.5:1 on both surfaces), axis names the text token,
axis and split lines the border and grid tokens, radar bands and box bodies the surface tokens,
text the font family, and the heatmap visual map the theme's sequential ramp.
"""
from __future__ import annotations

import pytest

from deepviz import engines
from deepviz.engines import native_spec
from deepviz.models import ChartSpec

THEMES = ["light", "dark"]
TEAMS = ["Core", "Web", "Data"]
ROWS = [{"team": team, "week": week, "hours": 10 + 3 * index + week % 4}
        for index, team in enumerate(TEAMS) for week in range(1, 9)]
FIELDS = {
    "bar": {"x": "team", "y": "hours"},
    "line": {"x": "week", "y": "hours", "color": "team"},
    "area": {"x": "week", "y": "hours"},
    "scatter": {"x": "week", "y": "hours"},
    "histogram": {"x": "hours"},
    "box": {"x": "team", "y": "hours"},
    "heatmap": {"x": "week", "y": "team", "color": "hours"},
}
# ECharts 6.1.0 draws axis labels without a color in #54555a (measured in Chromium, R2 journal).
ECHARTS_LABEL = "#54555a"


def _luminance(color: str) -> float:
    rgb = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _ratio(first: str, second: str) -> float:
    high, low = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def _native(kind: str, theme: str) -> dict:
    spec = ChartSpec(kind=kind, theme=theme, aggregation="none", **FIELDS[kind])
    native, _, _ = native_spec("echarts", ROWS, spec)
    return native


@pytest.mark.parametrize("theme", THEMES)
@pytest.mark.parametrize("kind", list(FIELDS))
def test_axis_labels_names_and_lines_use_the_theme_tokens(kind: str, theme: str) -> None:
    option = _native(kind, theme)
    tokens = engines.THEMES[theme]
    for name in ("xAxis", "yAxis"):
        axis = option[name]
        assert axis.get("axisLabel", {}).get("color") == tokens["muted"], name
        assert axis.get("nameTextStyle", {}).get("color") == tokens["text"], name
        assert axis.get("axisLine", {}).get("lineStyle", {}).get("color") == tokens["border"], name
        assert axis.get("splitLine", {}).get("lineStyle", {}).get("color") == tokens["grid"], name


@pytest.mark.parametrize("theme", THEMES)
def test_tick_labels_reach_4_5_to_1_on_the_surface(theme: str) -> None:
    option = _native("bar", theme)
    for name in ("xAxis", "yAxis"):
        color = option[name].get("axisLabel", {}).get("color", ECHARTS_LABEL)
        assert _ratio(color, engines.THEMES[theme]["surface"]) >= 4.5, name


@pytest.mark.parametrize("theme", THEMES)
def test_text_uses_the_theme_text_color_and_font_family(theme: str) -> None:
    option = _native("bar", theme)
    assert option["textStyle"] == {"color": engines.THEMES[theme]["text"], "fontFamily": engines.FONT_FAMILY}


@pytest.mark.parametrize("theme", THEMES)
def test_gauge_scale_labels_use_the_muted_token(theme: str) -> None:
    native, _, _ = native_spec("echarts", [{"metric": "CPU", "cpu_pct": 72.5}],
                               ChartSpec(kind="gauge", x="metric", y="cpu_pct", theme=theme))
    color = native["series"][0].get("axisLabel", {}).get("color", ECHARTS_LABEL)
    assert color == engines.THEMES[theme]["muted"]
    assert _ratio(color, engines.THEMES[theme]["surface"]) >= 4.5


@pytest.mark.parametrize("theme", THEMES)
def test_radar_names_bands_and_lines_use_the_theme_tokens(theme: str) -> None:
    native, _, _ = native_spec("echarts", ROWS, ChartSpec(kind="radar", x="team", y="hours", theme=theme))
    radar, tokens = native["radar"], engines.THEMES[theme]
    assert radar.get("axisName", {}).get("color") == tokens["muted"]
    assert radar.get("axisLine", {}).get("lineStyle", {}).get("color") == tokens["border"]
    assert radar.get("splitLine", {}).get("lineStyle", {}).get("color") == tokens["grid"]
    assert radar.get("splitArea", {}).get("areaStyle", {}).get("color") == [tokens["surface"], tokens["canvas"]]


@pytest.mark.parametrize("theme", THEMES)
def test_box_body_is_filled_with_the_surface_color(theme: str) -> None:
    series, = _native("box", theme)["series"]
    assert series.get("itemStyle", {}).get("color") == engines.THEMES[theme]["surface"]


@pytest.mark.parametrize("theme", THEMES)
def test_heatmap_visual_map_uses_the_theme_sequential_ramp(theme: str) -> None:
    option = _native("heatmap", theme)
    spec = ChartSpec(kind="heatmap", x="week", y="team", color="hours", theme=theme)
    assert option["visualMap"].get("inRange", {}).get("color") == engines._theme(spec)["sequential"]


@pytest.mark.parametrize("theme", THEMES)
def test_lowest_heatmap_cell_keeps_at_least_1_5_to_1_on_the_surface(theme: str) -> None:
    colors = _native("heatmap", theme)["visualMap"]["inRange"]["color"]
    assert _ratio(colors[0], engines.THEMES[theme]["surface"]) >= 1.5
