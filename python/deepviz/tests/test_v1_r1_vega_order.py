"""R1-22 (= Q1S-3, same family as #124): Vega-Lite grouped bars dodge in the legend's source order.

The regions arrive as North, South, East, West. Vega-Lite's default alphabetical order (East, North,
South, West) therefore fails these checks (D-029).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import vl_convert as vlc
from deepviz.engines import PALETTE
from deepviz.render import render

REGIONS = ["North", "South", "East", "West"]
MONTHS = ["Jan", "Feb", "Mar"]
SALES = [{"month": month, "region": region, "revenue": 1000 + 150 * i + 40 * j}
         for i, month in enumerate(MONTHS) for j, region in enumerate(REGIONS)]


def _scene(native: dict) -> tuple[list[dict], list[str]]:
    rects: list[dict] = []
    labels: list[str] = []

    def walk(node):
        if isinstance(node, dict):
            if node.get("role") == "mark" and node.get("marktype") == "rect":
                rects.extend(node.get("items", []))
            if node.get("role") == "legend-label":
                labels.extend(item.get("text") for item in node.get("items", []))
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(vlc.vegalite_to_scenegraph(native))
    return rects, labels


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_r1_22_vega_grouped_bars_dodge_in_legend_order(tmp_path, theme):
    artifact = render(SALES, {"kind": "bar", "x": "month", "y": "revenue", "color": "region", "theme": theme},
                      engine="vega", output_dir=tmp_path)
    manifest = json.loads(Path(next(p for p in artifact.paths if p.endswith("manifest.json"))).read_text("utf-8"))
    rects, labels = _scene(manifest["native_specs"][0])
    assert labels == REGIONS
    bars = sorted(rects, key=lambda item: item["x"])
    assert len(bars) == len(MONTHS) * len(REGIONS)
    # Within each month, left to right, the bars follow the legend: North, South, East, West.
    for start in range(0, len(bars), len(REGIONS)):
        assert [bar["fill"] for bar in bars[start:start + len(REGIONS)]] == list(PALETTE[:len(REGIONS)])
