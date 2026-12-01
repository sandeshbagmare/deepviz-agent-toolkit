"""Plotly payloads use DASH's design tokens from #94 (findings R2-4, V14 and V15).

Before this change `_plotly` set only the surface and text colors. plotly.js then drew the
single-color traces (pie slices, histogram, box, violin, radar, treemap, funnel) in its own
default colorway instead of PALETTE, the gauge bar in its default green, gridlines and zero lines
in its own grays, tick labels in the text color, and heatmaps in its built-in Viridis. Viridis
starts at #440154, about 1.1:1 against the dark surface #171b26, so the lowest cells read as
empty (Q1S on #111). Radar charts sat on plotly.js' white polar background in the dark theme,
where the light radial tick labels could not be read. Each payload now carries the palette as
its colorway, the font family, muted tick labels, grid and border lines from the tokens, the
surface as the polar background, and the theme's sequential ramp as the heatmap color scale.
Pie, treemap and sunburst parts take the palette in input order, as in ECharts, with black or
white labels inside the marks (``_label_color``): plotly.js picked #444 on the lighter palette
slots, about 3.2:1.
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
    "violin": {"x": "team", "y": "hours"},
    "heatmap": {"x": "week", "y": "team", "color": "hours"},
    "pie": {"x": "team", "y": "hours"},
    "treemap": {"x": "team", "y": "hours"},
    "sunburst": {"x": "team", "y": "hours"},
    "funnel": {"x": "team", "y": "hours"},
    "radar": {"x": "team", "y": "hours"},
    "gauge": {"x": "team", "y": "hours"},
}
CARTESIAN = ["bar", "line", "area", "scatter", "histogram", "box", "violin", "heatmap"]
# plotly.js named color scales by their lowest stop; before this change the payload named "Viridis".
NAMED_LOWEST = {"Viridis": "#440154"}


def _luminance(color: str) -> float:
    rgb = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _ratio(first: str, second: str) -> float:
    high, low = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def _native(kind: str, theme: str, rows: list[dict] | None = None, **fields) -> dict:
    spec = ChartSpec(kind=kind, theme=theme, aggregation="none", **(fields or FIELDS[kind]))
    native, _, _ = native_spec("plotly", ROWS if rows is None else rows, spec)
    return native


def _ramp(theme: str) -> list[list]:
    stops = engines._theme(ChartSpec(kind="heatmap", x="week", y="team", color="hours", theme=theme))["sequential"]
    return [[index / (len(stops) - 1), color] for index, color in enumerate(stops)]


@pytest.mark.parametrize("theme", THEMES)
@pytest.mark.parametrize("kind", list(FIELDS))
def test_every_kind_draws_in_the_shared_palette_and_font(kind: str, theme: str) -> None:
    layout = _native(kind, theme)["layout"]
    assert layout.get("colorway") == engines.PALETTE
    assert layout["font"] == {"color": engines.THEMES[theme]["text"], "family": engines.FONT_FAMILY}


@pytest.mark.parametrize("theme", THEMES)
@pytest.mark.parametrize("kind", CARTESIAN)
def test_cartesian_axes_draw_muted_ticks_and_token_lines(kind: str, theme: str) -> None:
    layout = _native(kind, theme)["layout"]
    tokens = engines.THEMES[theme]
    for name in ("xaxis", "yaxis"):
        axis = layout[name]
        assert axis.get("tickfont") == {"color": tokens["muted"]}, name
        assert (axis.get("gridcolor"), axis.get("linecolor"), axis.get("zerolinecolor")) == (
            tokens["grid"], tokens["border"], tokens["border"]), name
    assert _ratio(tokens["muted"], tokens["surface"]) >= 4.5


@pytest.mark.parametrize("theme", THEMES)
def test_radar_sits_on_the_surface_with_token_ticks_and_lines(theme: str) -> None:
    polar = _native("radar", theme)["layout"]["polar"]
    tokens = engines.THEMES[theme]
    assert polar.get("bgcolor") == tokens["surface"]
    assert polar["angularaxis"]["type"] == "category"
    for name in ("angularaxis", "radialaxis"):
        axis = polar.get(name, {})
        assert axis.get("tickfont") == {"color": tokens["muted"]}, name
        assert (axis.get("gridcolor"), axis.get("linecolor")) == (tokens["grid"], tokens["border"]), name


@pytest.mark.parametrize("theme", THEMES)
def test_gauge_bar_uses_the_first_palette_color(theme: str) -> None:
    trace, = _native("gauge", theme)["data"]
    assert trace["gauge"].get("bar", {}).get("color") == engines.PALETTE[0]


@pytest.mark.parametrize("theme", THEMES)
def test_heatmap_color_scale_is_the_theme_sequential_ramp(theme: str) -> None:
    trace, = _native("heatmap", theme)["data"]
    assert trace["colorscale"] == _ramp(theme)


@pytest.mark.parametrize("theme", THEMES)
def test_sparse_heatmap_uses_the_same_ramp(theme: str) -> None:
    rows = [{"day": f"day-{i}", "team": f"team-{i}", "sales": i} for i in range(1200)]
    trace, = _native("heatmap", theme, rows, x="day", y="team", color="sales")["data"]
    assert trace["colorscale"] == _ramp(theme)


@pytest.mark.parametrize("theme", THEMES)
def test_lowest_heatmap_cell_keeps_at_least_1_5_to_1_on_the_surface(theme: str) -> None:
    trace, = _native("heatmap", theme)["data"]
    scale = trace["colorscale"]
    lowest = NAMED_LOWEST[scale] if isinstance(scale, str) else scale[0][1]
    assert _ratio(lowest, engines.THEMES[theme]["surface"]) >= 1.5


@pytest.mark.parametrize("theme", THEMES)
@pytest.mark.parametrize("kind", ["pie", "treemap", "sunburst"])
def test_parts_take_the_palette_in_input_order_with_readable_inside_labels(kind: str, theme: str) -> None:
    rows = [{"team": f"team-{i}", "hours": 10 + i} for i in range(8)]
    trace, = _native(kind, theme, rows, x="team", y="hours")["data"]
    colors = trace.get("marker", {}).get("colors")
    assert colors == [engines.PALETTE[i % len(engines.PALETTE)] for i in range(8)]
    labels = trace.get("insidetextfont", {}).get("color")
    assert labels == [engines._label_color(color) for color in colors]
    assert min(_ratio(label, color) for label, color in zip(labels, colors, strict=True)) >= 4.5
