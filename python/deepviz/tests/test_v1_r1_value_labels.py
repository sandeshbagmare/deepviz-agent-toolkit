"""R1 Wave 3: values and part labels in the Vega-Lite and Matplotlib engines.

R1-34 (Vega gauge value), R1-27 and R1-33 (Vega pie, sunburst and treemap labels) and R1-16 (funnel
stage values in both engines, stages in input order per D-007). Each test failed on 76fda119.
"""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import vl_convert as vlc
from deepviz.engines import _colors, matplotlib_figure
from deepviz.models import ChartSpec
from deepviz.normalize import normalize
from deepviz.render import render
from matplotlib.colors import to_rgb

SVG = "{http://www.w3.org/2000/svg}"
BROWSERS = [{"browser": name, "share": share} for name, share in [
    ("Chrome", 64.2), ("Safari", 18.6), ("Edge", 5.3), ("Firefox", 3.1), ("Samsung", 2.4), ("Other", 6.4)]]
ENERGY = [{"source": name, "twh": value} for name, value in [
    ("Coal", 10430), ("Gas", 6630), ("Hydro", 4210), ("Nuclear", 2690), ("Wind", 2330), ("Solar", 1630)]]
BUDGET = [{"department": name, "budget": value} for name, value in [
    ("Engineering", 4_200_000), ("Sales", 2_600_000), ("Marketing", 1_500_000), ("Support", 900_000),
    ("Finance", 650_000), ("HR", 480_000), ("Legal", 320_000), ("Facilities", 260_000)]]
FUNNEL = [{"stage": name, "users": value} for name, value in [
    ("Visited", 12000), ("Signed up", 5200), ("Activated", 2600), ("Subscribed", 900), ("Renewed", 420)]]
CHECKOUT = [{"stage": name, "users": value} for name, value in [
    ("Viewed product", 48200), ("Added to cart", 15930), ("Started checkout", 9810), ("Entered payment", 7350),
    ("Purchased", 6120)]]
PARTS = [("pie", BROWSERS, "browser", "share"), ("sunburst", ENERGY, "source", "twh"),
         ("treemap", BUDGET, "department", "budget")]


def _render(rows, tmp_path, **spec):
    artifact = render(rows, spec, engine="vega", output_dir=tmp_path)
    paths = [Path(path) for path in artifact.paths]
    svg = ET.fromstring(next(path for path in paths if path.suffix == ".svg").read_text(encoding="utf-8"))
    manifest = json.loads(next(path for path in paths if path.name == "manifest.json").read_text(encoding="utf-8"))
    return artifact, manifest["native_specs"][0], svg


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


def _labels(native: dict) -> list[dict]:
    """Text drawn by data marks (axis, legend and title text are not marks)."""
    return [item for item in _scene(native, "text") if str(item.get("text", "")).strip()]


def _luminance(color) -> float:
    linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in to_rgb(color)]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(first, second) -> float:
    high, low = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def _background(kind: str, theme: str) -> str:
    return _colors(ChartSpec(kind=kind, theme=theme))[0]


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("value", [72, 140, -12, 37.5])
def test_r1_34_vega_gauge_draws_the_true_value_over_a_clamped_bar(tmp_path, value, theme):
    artifact, native, _ = _render([{"metric": "CPU", "utilization": value}], tmp_path, kind="gauge", x="metric",
                                  y="utilization", title="CPU utilization", theme=theme)
    labels = _labels(native)
    assert [label["text"] for label in labels] == [f"{value:g}"]
    assert _contrast(labels[0]["fill"], _background("gauge", theme)) >= 4.5
    bar, = _scene(native, "rect")
    assert bar["height"] == pytest.approx(native["height"] * min(100, max(0, value)) / 100)
    assert any("clamped" in warning for warning in artifact.warnings)


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("kind,rows,x,y", PARTS)
def test_r1_27_r1_33_parts_carry_readable_labels_inside_their_own_marks(tmp_path, kind, rows, x, y, theme):
    _, native, svg = _render(rows, tmp_path, kind=kind, x=x, y=y, theme=theme)
    assert x in {"".join(element.itertext()) for element in svg.iter(SVG + "text")}  # legend title kept
    labels = _labels(native)
    drawn = " ".join(str(label["text"]) for label in labels)
    total = sum(row[y] for row in rows)
    missing = [row[x] for row in rows if row[y] / total >= .05
               and row[x] not in drawn and f"{100 * row[y] / total:.0f}%" not in drawn]
    assert labels and missing == []
    parts = _scene(native, "rect" if kind == "treemap" else "arc")
    assert len(parts) == len(rows)
    for label in labels:
        if kind == "treemap":
            home = [part for part in parts if part["x"] <= label["x"] <= part["x"] + part["width"]]
        else:
            home = [part for part in parts if min(part["startAngle"], part["endAngle"]) <= label["theta"]
                    <= max(part["startAngle"], part["endAngle"])]
        assert len(home) == 1, label["text"]
        assert _contrast(label["fill"], home[0]["fill"]) >= 4.5, (label["text"], label["fill"], home[0]["fill"])


def test_r1_27_vega_pie_slices_follow_source_order(tmp_path):
    _, native, _ = _render(BROWSERS, tmp_path, kind="pie", x="browser", y="share")
    arcs = sorted(_scene(native, "arc"), key=lambda arc: min(arc["startAngle"], arc["endAngle"]))
    shares = [row["share"] / sum(r["share"] for r in BROWSERS) for row in BROWSERS]
    spans = [abs(arc["endAngle"] - arc["startAngle"]) / (2 * 3.141592653589793) for arc in arcs]
    assert spans == pytest.approx(shares)


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_r1_16_vega_funnel_shows_stage_values_in_input_order_without_position_ticks(tmp_path, theme):
    _, native, svg = _render(FUNNEL, tmp_path, kind="funnel", x="stage", y="users", theme=theme)
    labels = sorted(_labels(native), key=lambda label: label["y"])
    assert [label["text"] for label in labels] == [f'{row["users"]:,}' for row in FUNNEL]
    bars = sorted(_scene(native, "rect"), key=lambda bar: bar["y"])
    for label, bar in zip(labels, bars, strict=True):
        assert label["x"] == pytest.approx(bar["x"] + bar["width"])
        assert _contrast(label["fill"], _background("funnel", theme)) >= 4.5
    numbers = {"".join(element.itertext()) for element in svg.iter(SVG + "text")
               if "".join(element.itertext()).replace(",", "").isdigit()}
    assert numbers == {label["text"] for label in labels}


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [900, 240])
@pytest.mark.parametrize("rows", [FUNNEL, CHECKOUT], ids=["short-names", "long-names"])
def test_r1_16_matplotlib_funnel_shows_stage_values_in_input_order_without_position_ticks(theme, width, rows):
    chart = ChartSpec(kind="funnel", x="stage", y="users", theme=theme, width=width)
    figure, _ = matplotlib_figure([(normalize(rows, chart).records, chart)])
    figure.canvas.draw()
    renderer = figure.canvas.get_renderer()
    axis = figure.axes[0]
    stages = sorted(axis.get_yticklabels(), key=lambda label: -label.get_window_extent(renderer).y0)
    assert [label.get_text().replace("\n", " ") for label in stages] == [row["stage"] for row in rows]
    texts = {text.get_text(): text for text in axis.texts}
    assert set(texts) == {f'{row["users"]:,}' for row in rows}
    for bar, row in zip(axis.patches, rows, strict=True):
        text = texts[f'{row["users"]:,}']
        box, frame = text.get_window_extent(renderer), bar.get_window_extent(renderer)
        assert frame.y0 <= (box.y0 + box.y1) / 2 <= frame.y1
        inside = frame.x0 <= box.x0 and box.x1 <= frame.x1
        assert (inside or frame.x1 <= box.x0) and 0 <= box.x0 and box.x1 <= figure.bbox.width, row["stage"]
        ground = bar.get_facecolor() if inside else _colors(chart)[0]
        assert _contrast(text.get_color(), ground) >= 4.5, row["stage"]
    assert not [label.get_text() for label in axis.get_xticklabels() if label.get_text()]
    # The labels must not squeeze the plot: at 240 px the axes keep most of the free width.
    assert axis.get_window_extent(renderer).width >= .35 * width
    figure.clear()
