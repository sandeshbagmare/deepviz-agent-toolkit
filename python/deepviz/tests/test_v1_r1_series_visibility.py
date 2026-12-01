"""R1 Wave 3: every series stays visible (R1-6 = Q1-1 bubbles, Q1-2 radar series, Q1-3 = R1-24 areas).

Each test failed on 76fda119 except the proportional-area guard, which the bubble fix must keep.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest
import vl_convert as vlc
from deepviz.engines import PALETTE, matplotlib_figure
from deepviz.models import ChartSpec
from deepviz.normalize import normalize
from deepviz.render import render
from matplotlib.colors import to_hex

WORLD = [{"country": name, "continent": continent, "gdp_k": gdp, "life": life, "population_m": pop}
         for name, continent, gdp, life, pop in [
             ("Japan", "Asia", 34.0, 84.5, 124.5), ("India", "Asia", 2.5, 70.8, 1428.6),
             ("China", "Asia", 12.6, 78.6, 1410.7), ("Germany", "Europe", 52.7, 81.0, 84.5),
             ("Norway", "Europe", 87.9, 83.2, 5.5), ("Nigeria", "Africa", 1.6, 53.6, 223.8),
             ("Kenya", "Africa", 2.0, 62.1, 55.1), ("Brazil", "Americas", 10.0, 75.8, 216.4),
             ("United States", "Americas", 81.7, 77.4, 334.9), ("Australia", "Oceania", 64.7, 83.3, 26.6)]]
CONTINENTS = ["Asia", "Europe", "Africa", "Americas", "Oceania"]
METRICS = ("Performance", "Battery life", "Display", "Keyboard", "Portability", "Value")
LAPTOPS = {"Aero 14": (88, 71, 92, 64, 85, 58), "Nimbus 15": (76, 89, 70, 82, 61, 84)}
REVIEWS = [{"metric": metric, "product": product, "score": score}
           for product, scores in LAPTOPS.items() for metric, score in zip(METRICS, scores, strict=True)]
# The first series is lower than the second everywhere, so an opaque second area would hide it.
TRAFFIC = [{"day": f"2026-03-{day:02d}", "channel": channel, "visits": base + 40 * math.sin(day)}
           for channel, base in (("App", 300), ("Web", 900)) for day in range(1, 15)]


def _figure(rows: list[dict], **settings):
    chart = ChartSpec(**settings)
    figure, _ = matplotlib_figure([(normalize(rows, chart).records, chart)])
    figure.canvas.draw()
    return figure


@pytest.mark.parametrize("width,height", [(900, 520), (240, 300)])
def test_r1_6_bubble_markers_scale_to_the_plot_not_to_raw_size_values(width, height):
    figure = _figure(WORLD, kind="bubble", x="gdp_k", y="life", size="population_m", color="continent",
                     width=width, height=height)
    axis = figure.axes[0]
    box = axis.get_window_extent(figure.canvas.get_renderer())
    diameters = [math.sqrt(size) * figure.dpi / 72 for collection in axis.collections
                 for size in collection.get_sizes()]
    assert max(diameters) <= 0.2 * min(box.width, box.height), (max(diameters), box.width, box.height)
    assert [list(handle.get_sizes()) for handle in axis.get_legend().legend_handles] == [[40]] * len(CONTINENTS)
    figure.clear()


def test_r1_6_guard_bubble_marker_areas_stay_proportional_to_the_size_field():
    figure = _figure(WORLD, kind="bubble", x="gdp_k", y="life", size="population_m", color="continent")
    pairs = []
    for collection, group in zip(figure.axes[0].collections, CONTINENTS, strict=True):
        values = [row["population_m"] for row in WORLD if row["continent"] == group]
        pairs.extend(zip(values, collection.get_sizes(), strict=True))
    largest_value, largest_area = max(pairs)
    for value, area in pairs:
        if value / largest_value >= 0.05:  # tiny values may get a visible minimum size
            assert area / largest_area == pytest.approx(value / largest_value, rel=0.01)
    figure.clear()


def test_r1_6_bubble_without_size_field_draws_scatter_sized_markers():
    # REV-6 finding 2: without `size` every row has the same default size, which must not become the cap.
    sizes = {}
    for kind in ("bubble", "scatter"):
        figure = _figure(WORLD, kind=kind, x="gdp_k", y="life", color="continent")
        sizes[kind] = [list(collection.get_sizes()) for collection in figure.axes[0].collections]
        figure.clear()
    assert sizes["bubble"] == sizes["scatter"]


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_q1_2_matplotlib_radar_draws_one_polygon_per_color_series(theme):
    figure = _figure(REVIEWS, kind="radar", x="metric", y="score", color="product", aggregation="none", theme=theme)
    axis = figure.axes[0]
    assert [label.get_text() for label in axis.get_xticklabels()] == list(METRICS)
    rings = [line for line in axis.lines if line.get_label() in LAPTOPS]
    assert [line.get_label() for line in rings] == list(LAPTOPS)
    for line, scores in zip(rings, LAPTOPS.values(), strict=True):
        assert list(line.get_ydata()) == [*scores, scores[0]]
    assert len({to_hex(line.get_color()) for line in rings}) == 2
    assert len(axis.patches) == 2
    assert [text.get_text() for text in axis.get_legend().get_texts()] == list(LAPTOPS)
    figure.clear()


def test_q1_2_guard_single_series_radar_keeps_one_polygon():
    rows = [{"metric": metric, "score": score} for metric, score in zip(METRICS, LAPTOPS["Aero 14"], strict=True)]
    figure = _figure(rows, kind="radar", x="metric", y="score", aggregation="none")
    axis = figure.axes[0]
    assert len(axis.patches) == 1 and axis.get_legend() is None
    assert list(axis.lines[0].get_ydata()) == [*LAPTOPS["Aero 14"], LAPTOPS["Aero 14"][0]]
    figure.clear()


def test_q1_2_radar_keeps_repeated_categories_on_their_spoke():
    # REV-6 finding 3: a second Performance review for one product must not be dropped silently.
    rows = [*REVIEWS, {"metric": "Performance", "product": "Aero 14", "score": 80}]
    figure = _figure(rows, kind="radar", x="metric", y="score", color="product", aggregation="none")
    axis = figure.axes[0]
    assert [label.get_text() for label in axis.get_xticklabels()] == list(METRICS)
    ring = next(line for line in axis.lines if line.get_label() == "Aero 14")
    vertices = list(zip(ring.get_xdata(), ring.get_ydata(), strict=True))
    assert vertices[:2] == [(0, 88), (0, 80)]
    assert [score for _, score in vertices[2:-1]] == list(LAPTOPS["Aero 14"][1:])
    figure.clear()


def _scene(native: dict, marktype: str) -> list[dict]:
    def walk(node):
        if isinstance(node, dict):
            if node.get("marktype") == marktype and node.get("role") == "mark":
                return [node]
            return [mark for value in node.values() for mark in walk(value)]
        if isinstance(node, list):
            return [mark for value in node for mark in walk(value)]
        return []

    return [item for mark in walk(vlc.vegalite_to_scenegraph(native)) for item in mark.get("items", [])]


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_q1_3_vega_overlaid_areas_keep_every_series_visible(tmp_path, theme):
    artifact = render(TRAFFIC, {"kind": "area", "x": "day", "y": "visits", "color": "channel", "theme": theme},
                      engine="vega", output_dir=tmp_path)
    manifest = json.loads(Path(next(p for p in artifact.paths if p.endswith("manifest.json"))).read_text("utf-8"))
    native = manifest["native_specs"][0]
    areas, lines = _scene(native, "area"), _scene(native, "line")
    # Path marks list one scene item per point; every point of both series must be translucent.
    assert {area["fill"] for area in areas} == set(PALETTE[:2])
    assert all(area.get("fillOpacity", 1) <= .5 for area in areas)
    # Each series keeps a full-opacity edge in its own color, so the lower series shows through.
    assert {line["stroke"] for line in lines} == set(PALETTE[:2])
    assert all(line.get("opacity", 1) == 1 and line.get("strokeOpacity", 1) == 1 for line in lines)
