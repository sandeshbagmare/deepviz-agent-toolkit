"""#176: full radar identities must fit in the actual painted canvas."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import deepviz.engines as engines
import pytest
from deepviz.engines import native_spec
from deepviz.models import ChartSpec
from deepviz.render import render
from test_browser_acceptance import _open
from test_browser_acceptance import browser as browser
from test_browser_acceptance import runtimes as runtimes
from test_v1_r3_g2_essentials import (
    BACKGROUND,
    SCORES,
    _canvas,
    _contrast,
    _disjoint,
    _inside,
    _painted_color,
)

_PAINT = """() => {
  window.__radarPaint = [];
  const original = CanvasRenderingContext2D.prototype.fillText;
  CanvasRenderingContext2D.prototype.fillText = function(text, x, y, ...rest) {
    if (this.canvas === document.querySelector('#chart-0 canvas')) {
      const m = this.measureText(String(text)), transform = this.getTransform();
      const left = x - m.actualBoundingBoxLeft, right = x + m.actualBoundingBoxRight;
      const top = y - m.actualBoundingBoxAscent, bottom = y + m.actualBoundingBoxDescent;
      const corners = [[left, top], [right, top], [left, bottom], [right, bottom]]
        .map(([x, y]) => transform.transformPoint({x, y}));
      const xs = corners.map(p => p.x), ys = corners.map(p => p.y);
      window.__radarPaint.push({text: String(text), fill: String(this.fillStyle),
        opacity: this.globalAlpha, box: {x: Math.min(...xs), y: Math.min(...ys),
          width: Math.max(...xs) - Math.min(...xs), height: Math.max(...ys) - Math.min(...ys)}});
    }
    return Reflect.apply(original, this, [text, x, y, ...rest]);
  };
}"""
_SCENE = """() => {
  const chart = window.__deepvizAcceptance.charts[0];
  const root = chart.getContext().canvas.document.documentElement;
  const canvas = document.querySelector('#chart-0 canvas');
  const box = node => { const b = node.getBBox();
    return {x: b.x, y: b.y, width: b.width, height: b.height}; };
  const scales = Object.fromEntries(Object.entries(chart.getScale()).map(([name, scale]) =>
    [name, {domain: scale.getOptions().domain, range: scale.getOptions().range}]));
  return {width: canvas.width, height: canvas.height, center: chart.getCoordinate().getCenter(),
    scales, texts: [...root.querySelectorAll('text')].map(node => ({
      text: String(node.getAttribute('text') ?? ''), box: box(node)})),
    marks: [...root.querySelectorAll('.element')].map(node => ({box: box(node),
      points: node.__data__?.points || []})), painted: window.__radarPaint};
}"""


@pytest.fixture(scope="module")
def radar_layout(browser, runtimes, tmp_path_factory):
    root = tmp_path_factory.mktemp("r3-radar-layout")
    result = {}
    runtime = runtimes["antv"]
    assert runtime["version"] == "5.4.8"
    assert runtime["sha256"] == "7e7d346cab68c002a889dc6145bfc1f9ae1391be82ce8d514fb106ef3a6e6412"
    for theme in ("light", "dark"):
        for width, height in ((240, 320), (900, 520)):
            name = f"radar-{theme}-{width}"
            rows = [{"metric": metric, "score": score} for metric, score in SCORES]
            spec = ChartSpec(kind="radar", x="metric", y="score", aggregation="none",
                             title="Vehicle assessment", theme=theme, width=width, height=height)
            native, warnings, kind = native_spec("antv", rows, spec)
            assert warnings == [] and kind == "radar"
            assert [(row["_x"], row["_y"]) for row in native["data"]] == SCORES + SCORES[:1]
            json.dumps(native, allow_nan=False)
            artifact = render(rows, spec, "antv", root / name)
            html = next(Path(path) for path in artifact.paths if path.endswith(".html"))
            failures = []

            class ObservedBrowser:
                version = browser.version

                def new_context(self, failures=failures, **options):
                    context = browser.new_context(**options)
                    context.add_init_script(f"({_PAINT})();")
                    context.on("requestfailed", lambda request, failures=failures: failures.append(request.url))
                    return context

            with _open(ObservedBrowser(), html, runtime, "antv") as (page, info):
                page.set_viewport_size({"width": width + 40, "height": 900})
                assert info["readiness"] == "fulfilled", info
                assert not any(info[key] for key in ("page_errors", "console_errors", "unexpected_requests", "render_error")), info
                assert info["runtime_requests"] == [runtime["url"]]
                assert failures == []
                scene = page.evaluate(_SCENE)
                assert (scene["width"], scene["height"]) == (width, height)
                page.locator("#chart-0").screenshot(path=str(html.parent / "chart.png"), animations="disabled")
                scene.update(native=native, theme=theme, source_sha256=hashlib.sha256(
                    Path(engines.__file__).read_bytes()).hexdigest())
                (html.parent / "radar-bounds.json").write_text(json.dumps(scene, indent=2), encoding="utf-8")
                result[name] = scene
    return result


@pytest.mark.parametrize("theme,width", [(t, w) for t in ("light", "dark") for w in (240, 900)])
def test_radar_full_names_fit_scene_and_painted_bounds(radar_layout, theme, width):
    case = radar_layout[f"radar-{theme}-{width}"]
    names = {metric for metric, _ in SCORES}
    scene = [text for text in case["texts"] if text["text"] in names]
    painted = [text for text in case["painted"] if text["text"] in names]
    assert sorted(text["text"] for text in scene) == sorted(names)
    assert {text["text"] for text in painted} == names
    for texts in (scene, painted):
        for i, text in enumerate(texts):
            assert _inside(text["box"], _canvas(case)), text
            assert text["box"]["height"] <= 18, text
            assert all(_disjoint(text["box"], other["box"]) for other in texts[i + 1:]
                       if text["text"] != other["text"]), text
    assert min(_contrast(_painted_color(text, BACKGROUND[theme]), BACKGROUND[theme])
               for text in painted) >= 4.5
    polygon, = [mark for mark in case["marks"] if len(mark["points"]) >= len(SCORES)]
    distances = [math.dist(point, case["center"]) for point in polygon["points"][:len(SCORES)]]
    assert [distance / max(distances) for distance in distances] == pytest.approx(
        [value / 91 for _, value in SCORES], abs=.03)
    assert case["scales"]["x"]["domain"] == [metric for metric, _ in SCORES]


@pytest.mark.parametrize("theme,width", [(t, w) for t in ("light", "dark") for w in (240, 900)])
def test_radar_radial_ticks_and_title_remain_readable(radar_layout, theme, width):
    case = radar_layout[f"radar-{theme}-{width}"]
    assert case["scales"]["y"]["domain"] == [0, 100]
    for texts in (case["texts"], case["painted"]):
        texts = [text for text in texts if text["text"].strip()]
        for index, text in enumerate(texts):
            assert _inside(text["box"], _canvas(case)), text
            assert all(_disjoint(text["box"], other["box"]) for other in texts[index + 1:]
                       if text["text"] != other["text"]), text
    assert min(_contrast(_painted_color(text, BACKGROUND[theme]), BACKGROUND[theme])
               for text in case["painted"]) >= 4.5
