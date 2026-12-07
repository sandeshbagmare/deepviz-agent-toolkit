"""Q1-161-1/4: check final outline pixels and actual canvas tick alpha."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from deepviz.engines import native_spec
from deepviz.models import ChartSpec
from deepviz.render import render
from test_browser_acceptance import _open
from test_browser_acceptance import browser as browser
from test_browser_acceptance import runtimes as runtimes
from test_v1_r3_g2_essentials import BACKGROUND, _contrast, _hex, _painted_color

_TEXT_HOOK = """() => {
  window.__r3Text = [];
  const original = CanvasRenderingContext2D.prototype.fillText;
  CanvasRenderingContext2D.prototype.fillText = function(...args) {
    if (this.canvas === document.querySelector('#chart-0 canvas'))
      window.__r3Text.push({text: String(args[0]), fill: String(this.fillStyle), opacity: this.globalAlpha});
    return Reflect.apply(original, this, args);
  };
}"""
_MARKS = """() => {
  const root = window.__deepvizAcceptance.charts[0].getContext().canvas.document.documentElement;
  return [...root.querySelectorAll('.element')].map(node => ({
    stroke: node.getAttribute('stroke'), lineWidth: node.getAttribute('lineWidth'),
    box: {x: node.getBBox().x, y: node.getBBox().y},
    points: node.__data__?.points || []
  }));
}"""


def assert_outline_pixels(screenshot: str, outlines: list[dict]) -> list[dict]:
    """Inspect segment interiors in the original chart PNG, away from legend swatches."""
    from PIL import Image

    samples = []
    with Image.open(screenshot) as opened:
        image = opened.convert("RGB")
        for mark in outlines:
            color = _hex(mark["stroke"])
            rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
            hits = 0
            points = mark["points"]
            offset_x = mark["box"]["x"] - min(point[0] for point in points)
            offset_y = mark["box"]["y"] - min(point[1] for point in points)
            for left, right in zip(points, points[1:], strict=False):
                x = round((left[0] + right[0]) / 2 + offset_x)
                y = round((left[1] + right[1]) / 2 + offset_y)
                hits += sum(image.getpixel((px, py)) == rgb
                            for py in range(max(0, y - 2), min(image.height, y + 3))
                            for px in range(max(0, x - 2), min(image.width, x + 3)))
            samples.append({"color": color, "segment_interior_pixels": hits})
    assert samples and all(sample["segment_interior_pixels"] > 0 for sample in samples), samples
    return samples


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("kind", ["area", "box", "funnel"])
def test_native_ticks_do_not_inherit_translucent_theme_labels(theme, kind):
    native, _, _ = native_spec(
        "antv", [{"stage": "Trial", "value": 4}],
        ChartSpec(kind=kind, x="stage", y="value", theme=theme),
    )
    axes = [axis for axis in native["axis"].values() if axis is not False]
    assert axes and all(axis.get("labelOpacity") == 1 for axis in axes), axes


@pytest.fixture(scope="module")
def final_pixels(browser, runtimes, tmp_path_factory):
    root = tmp_path_factory.mktemp("r3-final-pixels")

    class ObservedBrowser:
        version = browser.version

        def new_context(self, **options):
            context = browser.new_context(**options)
            context.add_init_script(f"({_TEXT_HOOK})();")
            return context

    result = {}
    for theme in ("light", "dark"):
        for width in (900, 240):
            for kind in ("area", "box", "funnel"):
                name = f"{kind}-{theme}-{width}"
                rows = ([{"stage": x, "value": value, "source": series}
                         for x in (1, 2, 3) for series, value in (("Solar", 4), ("Grid", 8))]
                        if kind == "area" else [{"stage": "Trial", "value": v} for v in (1, 2, 3, 4, 5)])
                spec = {"kind": kind, "x": "stage", "y": "value", "theme": theme,
                        "width": width, "height": 520, "aggregation": "none", "title": name}
                if kind == "area":
                    spec["color"] = "source"
                artifact = render(rows, spec, "antv", root / name)
                html = next(Path(path) for path in artifact.paths if path.endswith(".html"))
                native = json.loads((html.parent / "manifest.json").read_text())["native_specs"][0]
                if kind == "area":
                    assert [(row["_x"], row["_y"], row["_color"]) for row in native["data"]] == [
                        (x, value, series) for x in (1, 2, 3) for series, value in (("Solar", 4), ("Grid", 8))]
                    assert native["scale"]["color"]["domain"] == ["Solar", "Grid"]
                    assert all(not mark.get("transform") for mark in native["children"])
                with _open(ObservedBrowser(), html, runtimes["antv"], "antv") as (page, info):
                    page.set_viewport_size({"width": width + 40, "height": 900})
                    failures = []
                    page.on("requestfailed", lambda request, failures=failures: failures.append(request.url))
                    assert info["readiness"] == "fulfilled", info
                    assert not any(info[key] for key in ("page_errors", "console_errors", "unexpected_requests")), info
                    assert info["runtime_requests"] == [runtimes["antv"]["url"]]
                    shot = html.parent / "chart.png"
                    page.locator("#chart-0").screenshot(path=str(shot), animations="disabled")
                    marks = page.evaluate(_MARKS)
                    ticks = [text for text in page.evaluate("window.__r3Text")
                             if re.fullmatch(r"[\d,.]+", text["text"]) or text["text"] == "Trial"]
                    assert ticks and not failures
                    result[name] = {"ticks": ticks, "marks": marks, "screenshot": str(shot), "theme": theme}
                    (html.parent / "final-pixels.json").write_text(json.dumps(result[name], indent=2))
    return result


@pytest.mark.parametrize("theme,width", [(t, w) for t in ("light", "dark") for w in (900, 240)])
def test_covered_area_outline_keeps_its_legend_color_in_final_pixels(final_pixels, theme, width):
    case = final_pixels[f"area-{theme}-{width}"]
    outlines = [mark for mark in case["marks"] if float(mark.get("lineWidth") or 0) >= 2]
    assert {_hex(mark["stroke"]) for mark in outlines} == {"#386cb0", "#b85c00"}
    assert_outline_pixels(case["screenshot"], outlines)


@pytest.mark.parametrize("name", [f"{kind}-{theme}-{width}" for kind in ("area", "box", "funnel")
                                 for theme in ("light", "dark") for width in (900, 240)])
def test_actual_canvas_ticks_meet_text_contrast(final_pixels, name):
    case = final_pixels[name]
    background = BACKGROUND[case["theme"]]
    contrasts = [_contrast(_painted_color(tick, background), background) for tick in case["ticks"]]
    assert min(contrasts) >= 4.5, {"name": name, "minimum_contrast": min(contrasts), "ticks": case["ticks"]}
