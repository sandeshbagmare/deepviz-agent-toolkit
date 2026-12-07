"""Q1 I1/I4: compact HTML presentation, unchanged replay and requested exports."""
from __future__ import annotations

import base64
import json
import xml.etree.ElementTree as ET
from io import StringIO
from pathlib import Path

import pytest
from deepviz.render import render
from test_browser_acceptance import browser, runtimes  # noqa: F401

ROW = {"label": "Alpha", "amount": 12, "other": 7, "series": "Replay"}


def _render(tmp_path, engine, theme="light", child_height=None):
    spec = {"kind": "dashboard", "title": "Single JSON object-root replay", "format": "json",
            "x": "label", "color": "series", "aggregation": "none", "theme": theme,
            "width": 1240, "height": 900, "columns": 2, "charts": [
                {"kind": "bar", "y": "amount", "title": "Amount: Alpha = 12"},
                {"kind": "line", "y": "other", "title": "Other: Alpha = 7"}]}
    if child_height is not None:
        for child in spec["charts"]:
            child["height"] = child_height
    artifact = render(StringIO(json.dumps(ROW)), spec, engine, tmp_path)
    paths = {Path(p).name: Path(p) for p in artifact.paths}
    manifest = json.loads(paths["manifest.json"].read_text(encoding="utf-8"))
    assert [c["records"] for c in manifest["charts"]] == [[ROW], [ROW]]
    assert [c["spec"]["height"] for c in manifest["charts"]] == [child_height or 840] * 2
    assert [c["spec"]["width"] for c in manifest["charts"]] == [610, 610]
    assert (artifact.input_count, artifact.output_count) == (1, 2)
    return paths, manifest


def _page(request, path, engine, width):
    context = request.getfixturevalue("browser").new_context(viewport={"width": width, "height": 800})
    context.set_offline(True)
    if engine in {"echarts", "antv"}:
        runtime = request.getfixturevalue("runtimes")[engine]
        context.route(runtime["url"], lambda route: route.fulfill(
            body=runtime["body"], content_type="application/javascript",
            headers={"Access-Control-Allow-Origin": "*"}))
    page = context.new_page()
    page.goto(path.as_uri())
    if engine in {"matplotlib", "vega"}:
        page.wait_for_function("[...document.images].every(i => i.complete && i.naturalWidth > 0)")
    else:
        page.evaluate("window.deepvizReady")
    return context, page


@pytest.mark.parametrize("engine", ["plotly", "echarts", "antv"])
@pytest.mark.parametrize("width", [280, 1280, 1920])
def test_html_dashboard_compacts_implicit_height_without_rewriting_native(engine, width, request, tmp_path):
    paths, manifest = _render(tmp_path, engine)
    context, page = _page(request, paths["chart.html"], engine, width)
    try:
        boxes = page.locator('[id^="chart-"][role="img"]').evaluate_all(
            "elements => elements.map(e => ({width:e.clientWidth,height:e.clientHeight}))")
        assert len(boxes) == 2
        assert all(280 <= box["height"] <= 320 for box in boxes), boxes
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        embedded = json.loads(page.locator("#deepviz-data").text_content())
        assert embedded == manifest["native_specs"]
        if engine == "plotly":
            assert all(p["layout"]["height"] == 840 for p in embedded)
            assert page.locator(".svg-container").first.bounding_box()["height"] <= 320
    finally:
        context.close()


@pytest.mark.parametrize("engine", ["matplotlib", "vega"])
@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [280, 1280, 1920])
def test_static_companion_reflows_panels_without_shrinking_glyphs(engine, theme, width, request, tmp_path):
    paths, _ = _render(tmp_path, engine, theme)
    context, page = _page(request, paths["chart.html"], engine, width)
    try:
        images = page.locator("main > section img")
        assert images.count() == 2, "Each panel needs its own responsive static presentation"
        boxes = [images.nth(i).bounding_box() for i in range(2)]
        assert all(230 <= box["width"] and 200 <= box["height"] <= 320 for box in boxes), boxes
        if width == 280:
            assert boxes[1]["y"] >= boxes[0]["y"] + boxes[0]["height"]
            for image in images.all():
                uri = image.evaluate("i => i.currentSrc")
                svg = ET.fromstring(base64.b64decode(uri.split(",", 1)[1]))
                view_width = float(svg.attrib["viewBox"].split()[2])
                assert image.bounding_box()["width"] / view_width >= 0.99, "SVG glyphs must not shrink"
        assert page.locator("details[open]").count() == 0
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.get_by_role("heading", level=1).is_visible()
    finally:
        context.close()


@pytest.mark.parametrize("engine", ["matplotlib", "vega"])
def test_dashboard_original_exports_keep_requested_dimensions(engine, tmp_path):
    paths, _ = _render(tmp_path, engine)
    if engine == "matplotlib":
        from PIL import Image
        with Image.open(paths["chart.png"]) as image:
            assert image.size == (1240, 900)
    else:
        svg = ET.fromstring(paths["chart.svg"].read_text(encoding="utf-8"))
        assert (svg.attrib["width"], svg.attrib["height"]) == ("1240", "900")


@pytest.mark.parametrize("engine", ["plotly", "echarts", "antv", "matplotlib", "vega"])
def test_explicit_child_height_remains_meaningful_in_companion(engine, request, tmp_path):
    paths, _ = _render(tmp_path, engine, child_height=420)
    context, page = _page(request, paths["chart.html"], engine, 1280)
    try:
        graphs = page.locator('main > section img, [id^="chart-"][role="img"]')
        assert graphs.count() == 2
        assert all(400 <= graph.bounding_box()["height"] <= 440 for graph in graphs.all())
    finally:
        context.close()
