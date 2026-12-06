"""R1 regression: static area series retain values, order, and visible colors."""

from __future__ import annotations

from typing import Any

import pytest
import vl_convert as vlc
from deepviz.engines import PALETTE, matplotlib_figure, native_spec
from deepviz.models import ChartSpec
from deepviz.normalize import normalize
from matplotlib.colors import to_rgba

ROWS = [
    {"t": 0, "value": 2, "region": "East"},
    {"t": 0, "value": 5, "region": "West"},
    {"t": 1, "value": 6, "region": "East"},
    {"t": 1, "value": 1, "region": "West"},
]
SERIES = ["East", "West"]
VALUES = [[2, 6], [5, 1]]


def _scene_items(value: Any, marktype: str) -> list[dict]:
    if isinstance(value, dict):
        if value.get("marktype") == marktype and value.get("role") == "mark":
            return list(value.get("items", []))
        return [item for child in value.values() for item in _scene_items(child, marktype)]
    if isinstance(value, list):
        return [item for child in value for item in _scene_items(child, marktype)]
    return []


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_r1_matplotlib_area_keeps_unstacked_source_series_with_solid_colored_edges(theme: str) -> None:
    spec = ChartSpec(kind="area", x="t", y="value", color="region", aggregation="none", theme=theme)
    records = normalize(ROWS, spec).records
    figure, warnings = matplotlib_figure([(records, spec)])
    try:
        axis = figure.axes[0]
        assert not warnings
        assert tuple(figure.get_facecolor()) == to_rgba("#171b26" if theme == "dark" else "#ffffff")
        assert [line.get_label() for line in axis.lines] == SERIES
        assert [list(line.get_ydata()) for line in axis.lines] == VALUES
        assert [line.get_color() for line in axis.lines] == PALETTE[:2]
        assert [line.get_linestyle() for line in axis.lines] == ["-", "-"]
        assert [tuple(collection.get_facecolors()[0]) for collection in axis.collections] == [
            to_rgba(PALETTE[0], alpha=.3), to_rgba(PALETTE[1], alpha=.3),
        ]
        assert [max(path.vertices[:, 1]) for collection in axis.collections for path in collection.get_paths()] == [6, 5]
    finally:
        figure.clear()


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_r1_vega_area_keeps_unstacked_source_values_and_visible_series_colors(theme: str) -> None:
    spec = ChartSpec(kind="area", x="t", y="value", color="region", aggregation="none", theme=theme)
    records = normalize(ROWS, spec).records
    native, warnings, _ = native_spec("vega", records, spec)

    assert not warnings
    data = native["data"]["values"]
    assert [(row["_color"], row["_x"], row["_y"]) for row in data] == [
        ("East", 0, 2), ("West", 0, 5), ("East", 1, 6), ("West", 1, 1),
    ]
    assert native["encoding"]["color"]["sort"] is None
    assert native["encoding"]["y"]["stack"] is None
    assert "strokeDash" not in native["encoding"]
    assert native["mark"]["fillOpacity"] == .3
    assert native["mark"]["line"] is True
    assert native["background"] == ("#171b26" if theme == "dark" else "#ffffff")

    scene = vlc.vegalite_to_scenegraph(native)
    areas = _scene_items(scene, "area")
    lines = _scene_items(scene, "line")
    assert {item["fill"] for item in areas} == set(PALETTE[:2])
    assert all(item.get("fillOpacity", 1) == .3 for item in areas)
    assert {item["stroke"] for item in lines} == set(PALETTE[:2])
    assert all(item.get("opacity", 1) == 1 and item.get("strokeOpacity", 1) == 1 for item in lines)
