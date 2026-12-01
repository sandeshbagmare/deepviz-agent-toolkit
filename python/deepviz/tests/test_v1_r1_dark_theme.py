"""R1 Wave 3: dark-theme visibility in the Matplotlib and Vega-Lite engines (R1-11, R1-18, R1-32).

Each test checks both themes: the dark case failed on 76fda119, the light case guards that the
fix keeps the light theme readable.
"""
from __future__ import annotations

import math
import random
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from deepviz.engines import _colors, matplotlib_figure
from deepviz.models import ChartSpec
from deepviz.normalize import normalize
from deepviz.render import render
from matplotlib.colors import to_hex, to_rgb

SVG = "{http://www.w3.org/2000/svg}"
SERVICES = ("auth", "search", "checkout", "profile")
OFFICES = [{"city": name, "lon": lon, "lat": lat, "region": region} for name, lon, lat, region in [
    ("Tokyo", 139.69, 35.69, "Asia"), ("Delhi", 77.21, 28.61, "Asia"), ("London", -0.13, 51.51, "Europe"),
    ("Berlin", 13.40, 52.52, "Europe"), ("Lagos", 3.38, 6.52, "Africa"), ("Cairo", 31.24, 30.04, "Africa"),
    ("New York", -74.01, 40.71, "Americas"), ("Sao Paulo", -46.63, -23.55, "Americas"),
    ("Sydney", 151.21, -33.87, "Oceania")]]


def _latencies() -> list[dict]:
    rng = random.Random(11)
    return [{"service": name, "latency_ms": round(rng.lognormvariate(math.log(mu), sigma), 1)}
            for name, mu, sigma in zip(SERVICES, (80, 140, 220, 95), (.3, .45, .35, .6), strict=True)
            for _ in range(80)]


def _luminance(color) -> float:
    linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in to_rgb(color)]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(first, second) -> float:
    high, low = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def _figure(rows: list[dict], **settings):
    chart = ChartSpec(**settings)
    figure, _ = matplotlib_figure([(normalize(rows, chart).records, chart)])
    figure.canvas.draw()
    return figure, _colors(chart)[0]


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_r1_11_box_whiskers_caps_edges_and_outliers_contrast_with_the_background(theme):
    figure, background = _figure(_latencies(), kind="box", x="service", y="latency_ms", aggregation="none",
                                 theme=theme)
    axis = figure.axes[0]
    weak = []
    for line in axis.lines:
        if line.get_linestyle() not in {"None", "none", ""} and _contrast(line.get_color(), background) < 3:
            weak.append(("line", to_hex(line.get_color())))
        if line.get_marker() not in {"None", "none", "", None} and len(line.get_xdata()):
            if _contrast(line.get_markeredgecolor(), background) < 3:
                weak.append(("outlier", to_hex(line.get_markeredgecolor())))
    for patch in axis.patches:
        if _contrast(patch.get_edgecolor(), background) < 3 and _contrast(patch.get_facecolor(), background) < 3:
            weak.append(("box", to_hex(patch.get_edgecolor())))
    assert len(axis.patches) == len(SERVICES)
    assert weak == []


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_r1_18_geo_axis_titles_use_the_theme_text_color(theme):
    figure, background = _figure(OFFICES, kind="geo", x="lon", y="lat", color="region", theme=theme)
    axis = figure.axes[0]
    assert (axis.get_xlabel(), axis.get_ylabel()) == ("Longitude", "Latitude")
    for label in (axis.xaxis.label, axis.yaxis.label):
        assert _contrast(label.get_color(), background) >= 4.5, (label.get_text(), to_hex(label.get_color()))


def _svg_texts(artifact) -> list[tuple[str, str]]:
    svg = ET.fromstring(Path(next(p for p in artifact.paths if p.endswith(".svg"))).read_text(encoding="utf-8"))
    return [("".join(element.itertext()), element.get("fill", "#000000")) for element in svg.iter(SVG + "text")]


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("composed", [False, True], ids=["chart", "dashboard"])
def test_r1_32_violin_facet_headers_contrast_with_the_background(tmp_path, theme, composed):
    violin = {"kind": "violin", "title": "Latency by service", "x": "service", "y": "latency_ms",
              "aggregation": "none", "theme": theme}
    if composed:
        spec = {"kind": "dashboard", "title": "Service health", "theme": theme,
                "charts": [{**violin, "data_path": "latency"}]}
        artifact = render({"latency": _latencies()}, spec, engine="vega", output_dir=tmp_path)
    else:
        artifact = render(_latencies(), violin, engine="vega", output_dir=tmp_path)
    texts = _svg_texts(artifact)
    background = _colors(ChartSpec(kind="violin", theme=theme))[0]
    assert set(SERVICES) <= {text for text, _ in texts}
    assert [(text, fill) for text, fill in texts if text.strip() and _contrast(fill, background) < 4.5] == []
