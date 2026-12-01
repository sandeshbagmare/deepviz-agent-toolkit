"""T15 (#100): hostile titles and labels stay literal text and never run, in Chromium, on every engine's page.

Release QA found that only G2 had a browser test with a hostile label. This file opens the HTML page of
every engine (Matplotlib, Plotly, Vega-Lite, ECharts, G2) in offline Chromium with a hostile chart
title and hostile category and series labels, hovers the hostile bar where the engine has tooltips,
and opens the static SVG that the Matplotlib and Vega pages embed. The payloads are the existing
constants ``test_n17_boundaries.ATTACK`` and ``test_n09_static_semantics.HOSTILE``, imported by name.

Each hostile page is compared with a twin page whose labels are plain text of the same length:
- literal: the ``h1``, the document title and the data-table cells hold the exact strings, and the
  chart shows them (SVG text for Plotly, canvas text for ECharts and G2, SVG file text for the
  static engines);
- inert: the same elements by tag as the twin, no inline event-handler attributes, the same window
  globals as the twin, no dialogs, no page or console errors and no request outside the artifact.

Enable with DEEPVIZ_BROWSER_TESTS=1 and DEEPVIZ_BROWSER_DEPS, as for test_browser_acceptance.py.
"""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest
import test_browser_acceptance as acceptance
from test_n09_static_semantics import HOSTILE as N09_HOSTILE
from test_n09_static_semantics import assert_svg_inert, svg_text
from test_n17_boundaries import ATTACK

pytestmark = pytest.mark.integration

browser = acceptance.browser  # module-scoped offline Chromium, skipped unless DEEPVIZ_BROWSER_TESTS=1
runtimes = acceptance.runtimes  # local, version-matched ECharts and G2 runtime bodies

ENGINES = ("matplotlib", "plotly", "vega", "echarts", "antv")
PAYLOADS = {"n17-attack": ATTACK, "n09-hostile": N09_HOSTILE}
CONTENT_TYPES = {".html": "text/html", ".svg": "image/svg+xml", ".png": "image/png", ".json": "application/json"}
TRAPS = """() => {
  const executed = window.__agtExecuted = [];
  for (const name of ['alert', 'confirm', 'prompt', 'print']) {
    window[name] = () => { executed.push(name); };
  }
}"""
SNAPSHOT = """() => {
  const tags = {};
  let handlers = 0;
  for (const node of document.querySelectorAll('*')) {
    tags[node.localName] = (tags[node.localName] || 0) + 1;
    for (const attribute of node.attributes) if (attribute.name.toLowerCase().startsWith('on')) handlers += 1;
  }
  const heading = document.querySelector('h1');
  const chart = document.querySelector('#chart-0');
  const hover = document.querySelector('#chart-0 .hoverlayer');
  const observed = window.__deepvizAcceptance;
  return {
    tags, handlers,
    globals: Object.getOwnPropertyNames(window).sort(),
    executed: window.__agtExecuted ? [...window.__agtExecuted] : ['traps-missing'],
    h1: heading ? heading.textContent : null,
    title: document.title,
    cells: [...document.querySelectorAll('tbody td')].map(cell => cell.textContent),
    chart_text: chart ? chart.textContent : '',
    hover_text: hover ? hover.textContent : '',
    body_text: (document.body || document.documentElement).textContent,
    drawn: observed ? [...observed.drawnText] : [],
    images: [...document.querySelectorAll('img')].map(image => image.complete && image.naturalWidth > 0),
  };
}"""
SHOW_TIP_ECHARTS = """() => echarts.getInstanceByDom(document.getElementById('chart-0'))
  .dispatchAction({type: 'showTip', seriesIndex: 0, dataIndex: 0})"""


def plain_twin(text: str) -> str:
    """Plain text of the same length that keeps the label's spaces and line separators."""
    return "".join(char if char.isspace() else "T" for char in text)


def occurrences(page: Any, text: str) -> int:
    return int(page.evaluate("text => (document.body || document.documentElement).textContent.split(text).length - 1",
                             text))


def svg_forms(engine: str, label: str) -> list[str]:
    """Text the static SVG must hold. Matplotlib draws glyphs and records the string in an XML-escaped
    comment; Vega writes text elements and breaks lines at U+2028 and U+2029."""
    if engine == "matplotlib":
        from matplotlib.backends.backend_svg import _escape_comment

        return [_escape_comment(label)]
    return [part for part in label.replace("\u2029", "\u2028").split("\u2028") if part]


def chart_rows(label: str, other: str) -> list[dict[str, Any]]:
    return [{"category": label, "series": label, "value": 7}, {"category": other, "series": other, "value": 19}]


def render_page(tmp_path: Path, engine: str, label: str) -> Path:
    from deepviz.models import ChartSpec
    from deepviz.render import render

    spec = ChartSpec(kind="bar", title=label, x="category", y="value", color="series",
                     aggregation="none", width=900, height=420)
    artifact = render(chart_rows(label, "Plain"), spec, engine, tmp_path)
    return next(Path(path) for path in artifact.paths if Path(path).suffix == ".html")


@contextmanager
def open_document(chromium: Any, document: Path, runtime: dict[str, Any] | None) -> Iterator[tuple[Any, dict[str, Any]]]:
    """Serve only the artifact's own files (and a local runtime) to an offline page; record everything else."""
    context = chromium.new_context(viewport={"width": 1200, "height": 900}, device_scale_factor=1, locale="en-US",
                                   timezone_id="UTC", service_workers="block", accept_downloads=False)
    context.set_offline(True)
    context.add_init_script(script=f"({acceptance._OBSERVE})()")
    context.add_init_script(script=f"({TRAPS})()")
    seen: dict[str, Any] = {"page_errors": [], "console_errors": [], "unexpected_requests": [], "dialogs": []}
    files = {f"{acceptance._ORIGIN}/{path.name}": path for path in document.parent.iterdir() if path.is_file()}
    page = context.new_page()
    page.on("pageerror", lambda error: seen["page_errors"].append(str(error)))
    page.on("console", lambda message: seen["console_errors"].append(message.text) if message.type == "error" else None)

    def on_dialog(dialog: Any) -> None:
        seen["dialogs"].append(dialog.type)
        dialog.dismiss()

    page.on("dialog", on_dialog)

    def route_request(route: Any) -> None:
        url = route.request.url
        if url in files:
            kind = CONTENT_TYPES.get(files[url].suffix, "application/octet-stream")
            route.fulfill(body=files[url].read_bytes(), content_type=kind)
        elif runtime is not None and url == runtime["url"]:
            route.fulfill(body=runtime["body"], content_type="text/javascript")
        elif url == f"{acceptance._ORIGIN}/favicon.ico":
            route.fulfill(status=204)
        else:
            seen["unexpected_requests"].append(url)
            route.abort("blockedbyclient")

    context.route("**/*", route_request)
    try:
        page.goto(f"{acceptance._ORIGIN}/{document.name}", wait_until="load")
        if page.evaluate("!!window.deepvizReady && typeof window.deepvizReady.then === 'function'"):
            page.wait_for_function("window.__deepvizAcceptance.status !== 'pending'", timeout=15000)
        seen["readiness"] = page.evaluate("window.__deepvizAcceptance ? window.__deepvizAcceptance.status : null")
        page.wait_for_timeout(300)
        yield page, seen
    finally:
        try:
            if document.suffix == ".html":
                page.screenshot(path=str(document.parent / f"{document.stem}-browser.png"), full_page=True,
                                animations="disabled")
        finally:
            context.close()


def hover_first_bar(page: Any, engine: str, label: str) -> None:
    """Show the tooltip of the label's bar; for G2, sweep the plot until the tooltip shows the label."""
    if engine == "plotly":
        box = page.locator("#chart-0 .point").first.bounding_box()
        assert box is not None
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    elif engine == "echarts":
        page.evaluate(SHOW_TIP_ECHARTS)
    elif engine == "antv":
        before = occurrences(page, label)
        box = page.locator("#chart-0 canvas").bounding_box()
        assert box is not None
        for fraction_y in (0.85, 0.7, 0.55):
            for fraction_x in (0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85):
                page.mouse.move(box["x"] + box["width"] * fraction_x, box["y"] + box["height"] * fraction_y)
                page.wait_for_timeout(120)  # the pinned G2 runtime throttles tooltip updates by 50 ms
                if occurrences(page, label) > before:
                    return
    page.wait_for_timeout(300)


def visit(chromium: Any, document: Path, engine: str, runtime: dict[str, Any] | None, label: str) -> dict[str, Any]:
    with open_document(chromium, document, runtime) as (page, seen):
        seen["loaded"] = page.evaluate(SNAPSHOT)
        if engine in ("plotly", "echarts", "antv"):
            hover_first_bar(page, engine, label)
            seen["hovered"] = page.evaluate(SNAPSHOT)
    return seen


def assert_inert(hostile: dict[str, Any], twin: dict[str, Any], stage: str) -> None:
    for seen in (hostile, twin):
        assert seen["dialogs"] == [] and seen[stage]["executed"] == [], "a dialog or trapped call ran"
        assert seen["page_errors"] == [] and seen["console_errors"] == [], "the page logged errors"
        assert seen["unexpected_requests"] == [], "the page requested something outside the artifact"
        assert seen[stage]["handlers"] == 0, "an element carries an inline event-handler attribute"
    assert hostile[stage]["tags"] == twin[stage]["tags"], "hostile text changed the page's elements"
    assert hostile[stage]["globals"] == twin[stage]["globals"], "hostile text changed the window globals"


@pytest.mark.parametrize("payload", list(PAYLOADS))
@pytest.mark.parametrize("engine", ENGINES)
def test_hostile_title_and_labels_are_literal_and_inert_on_every_engine_page(
    browser: Any, runtimes: dict[str, dict[str, Any]], tmp_path: Path, engine: str, payload: str,
) -> None:
    label = PAYLOADS[payload]
    hostile_page = render_page(tmp_path / "hostile", engine, label)
    twin_page = render_page(tmp_path / "twin", engine, plain_twin(label))
    runtime = runtimes.get(engine)
    hostile = visit(browser, hostile_page, engine, runtime, label)
    twin = visit(browser, twin_page, engine, runtime, plain_twin(label))

    if runtime is not None:
        assert hostile["readiness"] == twin["readiness"] == "fulfilled"
    assert_inert(hostile, twin, "loaded")
    loaded = hostile["loaded"]
    assert loaded["h1"] == label, "the h1 does not hold the literal title"
    assert label in loaded["title"], "the document title does not hold the literal title"
    assert loaded["cells"].count(label) == 2, "the data table does not hold the literal labels"
    assert all(loaded["images"]), "an embedded chart image did not load"
    if engine in ("plotly", "echarts", "antv"):
        assert label in loaded["chart_text"] or label in loaded["drawn"], "the chart does not show the literal label"
    else:
        svg = (hostile_page.parent / "chart.svg").read_text(encoding="utf-8")
        assert_svg_inert(svg)
        assert all(part in svg_text(svg) for part in svg_forms(engine, label)), "the chart SVG lost the literal label"

    if engine in ("plotly", "echarts", "antv"):
        assert_inert(hostile, twin, "hovered")
        shown = hostile["hovered"]["body_text"].count(label) - hostile["loaded"]["body_text"].count(label)
        if engine == "antv":
            # The G2 native spec sets tooltip: False, so the page has no tooltip markup to inject into.
            assert shown == 0, "hovering the G2 chart added text although its tooltips are disabled"
        else:
            assert shown > 0, "the tooltip does not show the literal label"


@pytest.mark.parametrize("payload", list(PAYLOADS))
@pytest.mark.parametrize("engine", ["matplotlib", "vega"])
def test_static_chart_svg_opened_as_a_document_runs_nothing(
    browser: Any, tmp_path: Path, engine: str, payload: str,
) -> None:
    label = PAYLOADS[payload]
    hostile_svg = render_page(tmp_path / "hostile", engine, label).parent / "chart.svg"
    twin_svg = render_page(tmp_path / "twin", engine, plain_twin(label)).parent / "chart.svg"
    hostile = visit(browser, hostile_svg, engine, None, label)
    twin = visit(browser, twin_svg, engine, None, plain_twin(label))
    for seen in (hostile, twin):
        assert seen["dialogs"] == [] and seen["loaded"]["executed"] == [], "a dialog or trapped call ran"
        assert seen["page_errors"] == [] and seen["console_errors"] == [], "the SVG document logged errors"
        assert seen["unexpected_requests"] == [], "the SVG document requested something outside the artifact"
        assert seen["loaded"]["handlers"] == 0, "an SVG element carries an inline event-handler attribute"
    assert hostile["loaded"]["globals"] == twin["loaded"]["globals"], "hostile text changed the window globals"
    if engine == "vega":
        assert hostile["loaded"]["tags"] == twin["loaded"]["tags"], "hostile text changed the SVG elements"
