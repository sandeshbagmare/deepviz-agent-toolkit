"""DASH v1.0.0 dashboard sizing tests (PR 3).

DASH-4 (D-031): dashboard child charts are at least 280 px tall, a static Matplotlib
dashboard keeps the dashboard's width and is as tall as its rows of panels, and the Vega
dashboard SVG keeps the size of its content instead of being squeezed into the parent's
900 x 520. A ChartSpec dashboard sizes its children like the same dict. R1-39: a static
companion page shows a 900 px chart across the whole width of a 240 px viewport.
"""
from __future__ import annotations

import json
import os
import warnings
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from deepviz.render import render

ENGINES = ["plotly", "vega", "echarts", "antv", "matplotlib"]
ROWS = [{"region": region, "service": service, "requests": 10 + 7 * i + j, "latency_ms": 90.5 + 13 * i - j}
        for i, region in enumerate(["North", "South", "East", "West", "Central"])
        for j, service in enumerate(["web", "api"])]
EIGHT = {"kind": "dashboard", "title": "Service health", "x": "region", "y": "requests", "columns": 2,
         "charts": [{"kind": kind, "title": f"Panel {i}"}
                    for i, kind in enumerate(["bar", "line", "area", "scatter"] * 2)]}


def _path(artifact, suffix: str) -> Path:
    return next(Path(p) for p in artifact.paths if p.endswith(suffix))


@pytest.mark.parametrize("engine", ENGINES)
def test_dashboard_children_are_at_least_280_px_tall(engine: str, tmp_path: Path) -> None:
    spec = {**EIGHT, "charts": [*EIGHT["charts"][:7], {"kind": "bar", "title": "Short", "height": 220}]}
    artifact = render(ROWS, spec, engine, tmp_path)
    manifest = json.loads(_path(artifact, "manifest.json").read_text(encoding="utf-8"))
    # 4 rows in the default 520 px parent left 100 px per chart; an explicit height is kept.
    assert [chart["spec"]["height"] for chart in manifest["charts"]] == [280] * 7 + [220]
    if engine in {"plotly", "echarts", "antv"}:
        assert _path(artifact, ".html").read_text(encoding="utf-8").count(";height:280px;") == 7


def test_matplotlib_dashboard_canvas_grows_with_its_rows(tmp_path: Path) -> None:
    from PIL import Image

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        artifact = render(ROWS, EIGHT, "matplotlib", tmp_path)
    with Image.open(_path(artifact, ".png")) as image:
        assert image.size == (900, 60 + 4 * 280 + 3 * 20)
    assert not [w for w in caught if "tight" in str(w.message).lower()], "panels still overlap"


def test_vega_dashboard_svg_keeps_the_size_of_its_content(tmp_path: Path) -> None:
    artifact = render(ROWS, EIGHT, "vega", tmp_path)
    svg = ET.fromstring(_path(artifact, ".svg").read_text(encoding="utf-8"))
    box = [float(value) for value in svg.attrib["viewBox"].split()]
    assert float(svg.attrib["width"].removesuffix("px")) == pytest.approx(box[2])
    assert float(svg.attrib["height"].removesuffix("px")) == pytest.approx(box[3])
    assert box[3] > 4 * 280, "four rows of 280 px panels"


def test_chartspec_and_dict_dashboards_size_children_alike(tmp_path: Path) -> None:
    from deepviz.models import ChartSpec

    sizes = []
    for name, spec in (("dict", EIGHT), ("model", ChartSpec.model_validate(EIGHT))):
        artifact = render(ROWS, spec, "echarts", tmp_path / name)
        manifest = json.loads(_path(artifact, "manifest.json").read_text(encoding="utf-8"))
        sizes.append([(chart["spec"]["width"], chart["spec"]["height"]) for chart in manifest["charts"]])
    # Before: the children of a ChartSpec dashboard kept the 900 x 520 defaults.
    assert sizes[0] == sizes[1] == [(440, 280)] * 8


@pytest.fixture(scope="module")
def chromium():
    if os.environ.get("DEEPVIZ_BROWSER_TESTS") != "1":
        pytest.skip("Set DEEPVIZ_BROWSER_TESTS=1 to run local Chromium checks")
    sync_playwright = pytest.importorskip(
        "playwright.sync_api", reason="DEEPVIZ_BROWSER_TESTS is set but Python playwright is not installed"
    ).sync_playwright
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            yield browser
        finally:
            browser.close()


@pytest.mark.integration
@pytest.mark.parametrize("engine", ["vega", "matplotlib"])
def test_static_companion_shows_a_900_px_chart_across_a_240_px_viewport(
    chromium, engine: str, tmp_path: Path,
) -> None:
    artifact = render(ROWS, {"kind": "bar", "title": "Requests by region", "x": "region", "y": "requests"},
                      engine, tmp_path)
    context = chromium.new_context(viewport={"width": 240, "height": 400})
    context.set_offline(True)
    page = context.new_page()
    try:
        page.goto(_path(artifact, ".html").as_uri())
        page.wait_for_function("[...document.images].every(image => image.complete)")
        left, width, height, natural_width, natural_height = page.evaluate("""() => {
          const image = document.querySelector('figure img'); const box = image.getBoundingClientRect();
          return [box.left, box.width, box.height, image.naturalWidth, image.naturalHeight]; }""")
    finally:
        context.close()
    # Before: 120 px wide on main (figure margins), 200 px after DASH-3 (20 px body margin).
    assert left == 8 and width == pytest.approx(224, abs=0.5), (left, width)
    assert height / width == pytest.approx(natural_height / natural_width, rel=0.01)
