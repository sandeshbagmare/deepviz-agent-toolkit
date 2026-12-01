"""DASH v1.0.0 page-shell tests (Wave 2 shell PR).

V1 / D-016: the shell owns titles. V10: "View data" headers and cells never break mid-word.
V11: page-wide notes (the jsDelivr network note) appear once per page. DASH-2: no float noise.
DASH-3: the static companion image keeps its width. D-012: View data never fails a chart.
D-015: the table kind is an HTML table drawn by the shell on HTML pages.
"""
from __future__ import annotations

import json
import os
from html.parser import HTMLParser
from pathlib import Path

import pytest
from deepviz.render import render

ENGINES = ["plotly", "vega", "echarts", "antv", "matplotlib"]
HTML_ENGINES = ["plotly", "echarts", "antv"]
ROWS = [{"region": "North", "requests": 7, "latency_ms": 120.5},
        {"region": "South", "requests": 19, "latency_ms": 98.25},
        {"region": "East", "requests": 31, "latency_ms": 143.0}]
WIDE = [{"date": f"2026-11-{day % 30 + 1:02d}", "service": "web", "region": "North America",
         "latency_ms": 100.5 + day % 97, "requests": 400 + day, "cpu_pct": 72.5} for day in range(2_000)]
# A word that wraps at a position not preceded by a hyphen, slash or dash is a mid-word break.
MIDWORD = """() => {
  const broken = [];
  const range = document.createRange();
  for (const cell of document.querySelectorAll('main table th, main table td')) {
    for (const node of cell.childNodes) {
      if (node.nodeType !== Node.TEXT_NODE) continue;
      const text = node.textContent;
      for (const match of text.matchAll(/\\S+/g)) {
        let previous = null;
        for (let k = match.index; k < match.index + match[0].length; k++) {
          range.setStart(node, k); range.setEnd(node, k + 1);
          const rects = range.getClientRects();
          if (!rects.length) continue;
          const top = Math.round(rects[0].top);
          if (previous !== null && top > previous + 2 && !/[-\\/\\u2013\\u2014]/.test(text[k - 1])) {
            broken.push(cell.tagName + ':' + match[0]);
            break;
          }
          previous = top;
        }
      }
    }
  }
  return broken;
}"""
COUNT_READINESS = """() => {
  window.__readiness = {sets: 0, status: 'unassigned'};
  let value;
  Object.defineProperty(window, 'deepvizReady', {configurable: true, get: () => value, set: next => {
    value = next; window.__readiness.sets += 1; window.__readiness.status = 'pending';
    next.then(() => { window.__readiness.status = 'fulfilled'; },
              error => { window.__readiness.status = 'rejected: ' + error; });
  }});
}"""


class _Page(HTMLParser):
    """Heading texts and visible text of a generated page (script, style and title excluded)."""

    def __init__(self) -> None:
        super().__init__()
        self.open: list[str] = []
        self.headings: list[str] = []
        self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag not in {"meta", "img", "br", "link", "input"}:
            self.open.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in self.open:
            while self.open.pop() != tag:
                pass

    def handle_data(self, data: str) -> None:
        if {"script", "style", "title"} & set(self.open):
            return
        if self.open and self.open[-1] in {"h1", "h2", "h3"}:
            self.headings.append(data.strip())
        self.text.append(data)


def _render(engine: str, spec: dict, tmp_path: Path, rows: list[dict] = ROWS) -> tuple:
    artifact = render(rows, spec, engine, tmp_path)
    paths = {Path(p).name: Path(p) for p in artifact.paths}
    manifest = json.loads(paths["manifest.json"].read_text(encoding="utf-8"))
    return artifact, paths["chart.html"].read_text(encoding="utf-8"), manifest


def _page(engine: str, spec: dict, tmp_path: Path) -> _Page:
    page = _Page()
    page.feed(_render(engine, spec, tmp_path)[1])
    return page


def _embedded(html: str) -> list:
    start = html.index('<script id="deepviz-data" type="application/json">')
    return json.loads(html[start:].split(">", 1)[1].split("</script>", 1)[0])


@pytest.mark.parametrize("engine", ENGINES)
def test_single_chart_page_shows_its_title_in_one_heading(engine: str, tmp_path: Path) -> None:
    spec = {"kind": "bar", "title": "Requests by region", "x": "region", "y": "requests", "aggregation": "none"}
    page = _page(engine, spec, tmp_path)
    assert page.headings.count("Requests by region") == 1, page.headings


@pytest.mark.parametrize("engine", HTML_ENGINES)
def test_embedded_payloads_leave_titles_to_the_shell(engine: str, tmp_path: Path) -> None:
    charts = [{"kind": "bar", "title": "Requests by region", "x": "region", "y": "requests"},
              {"kind": "line", "title": "Latency by region", "x": "region", "y": "latency_ms"}]
    _, html, manifest = _render(engine, {"kind": "dashboard", "title": "Service health", "charts": charts}, tmp_path)
    page = _Page()
    page.feed(html)
    assert page.headings == ["Service health", "Requests by region", "Latency by region"]
    # The embedded payloads stay the manifest's native specs, titles included; the
    # bootstrap drops the in-chart title right before the engine draws.
    assert _embedded(html) == manifest["native_specs"]
    for native, child in zip(manifest["native_specs"], charts, strict=True):
        title = native["layout"]["title"] if engine == "plotly" else native["title"]
        assert (title["text"] if isinstance(title, dict) else title) == child["title"]
    drop = "if(q.layout)delete q.layout.title;" if engine == "plotly" else "const{title,...o}=p;"
    assert html.count(drop) == 1


@pytest.mark.parametrize("engine", ["vega", "matplotlib"])
def test_static_companion_hides_its_heading_and_keeps_the_image_width(engine: str, tmp_path: Path) -> None:
    spec = {"kind": "bar", "title": "Requests by region", "x": "region", "y": "requests", "width": 240}
    _, html, _ = _render(engine, spec, tmp_path)
    assert "<h1 class=dv-sr-only>Requests by region</h1>" in html
    assert "figure{margin:0}" in html and "<h2>" not in html


@pytest.mark.parametrize("engine", ["echarts", "antv"])
def test_dashboard_states_the_network_note_once(engine: str, tmp_path: Path) -> None:
    spec = {"kind": "dashboard", "title": "Service health", "charts": [
        {"kind": "bar", "title": f"Panel {i}", "x": "region", "y": "requests"} for i in range(3)]}
    page = _page(engine, spec, tmp_path)
    assert "".join(page.text).count("requires network access") == 1


def test_view_data_shows_floats_without_binary_noise(tmp_path: Path) -> None:
    rows = [{"region": "North", "latency_ms": 0.1}, {"region": "North", "latency_ms": 0.2}]
    spec = {"kind": "bar", "x": "region", "y": "latency_ms", "aggregation": "mean"}
    _, html, manifest = _render("echarts", spec, tmp_path, rows)
    assert manifest["charts"][0]["records"][0]["latency_ms"] == (0.1 + 0.2) / 2 == 0.15000000000000002
    assert "<td>0.15</td>" in html and "0.15000000000000002" not in html.split("<script")[0]


@pytest.mark.parametrize("engine", ENGINES)
def test_view_data_shows_the_fields_the_chart_draws(engine: str, tmp_path: Path) -> None:
    spec = {"kind": "histogram", "title": "Latency", "x": "latency_ms", "aggregation": "none"}
    artifact, html, _ = _render(engine, spec, tmp_path, WIDE)
    assert '<thead><tr><th scope="col">latency_ms</th></tr></thead>' in html
    assert html.count("<tr>") == 1 + 2_000
    assert not [w for w in artifact.warnings if w.startswith("View data")]


@pytest.mark.parametrize("engine", ["echarts", "matplotlib"])
def test_truncated_view_data_is_stated_on_the_page_and_in_warnings(engine: str, tmp_path: Path) -> None:
    # No mapped fields, so View data keeps all 6 columns: (1,665 + 1) x 6 cells fit in 10,000.
    artifact, html, manifest = _render(engine, {"kind": "scatter", "aggregation": "none"}, tmp_path, WIDE)
    warning = "View data shows 1,665 of 2,000 rows; all rows are in manifest.json."
    assert warning in artifact.warnings and warning in manifest["charts"][0]["warnings"]
    assert len(manifest["charts"][0]["records"]) == 2_000
    assert "<p>Showing 1,665 of 2,000 rows. All 2,000 rows are in manifest.json.</p>" in html
    assert "View data (1,665 of 2,000 rows, 1 note)" in html and html.count("<tr>") == 1 + 1_665


@pytest.mark.parametrize("engine", HTML_ENGINES)
def test_table_kind_is_an_open_html_table_drawn_by_the_shell(engine: str, tmp_path: Path) -> None:
    spec = {"kind": "table", "title": "Requests by region", "aggregation": "none"}
    artifact, html, manifest = _render(engine, spec, tmp_path)
    assert 'id="chart-0"' not in html and "<details open>" in html
    assert all(f"<td>{value}</td>" in html for value in ("North", "19", "143.0"))
    note = [w for w in artifact.warnings if w.startswith("Table drawn by the page shell")]
    assert len(note) == 1 and note == [w for w in manifest["charts"][0]["warnings"] if w in note]
    assert manifest["native_specs"][0] and _embedded(html) == manifest["native_specs"]
    assert "jsdelivr" not in html.lower() and len(html) < 100_000, "no runtime is needed for a table-only page"


@pytest.mark.parametrize("engine", ["vega", "matplotlib"])
def test_static_table_kind_keeps_the_engine_drawing(engine: str, tmp_path: Path) -> None:
    artifact, html, _ = _render(engine, {"kind": "table", "title": "Requests", "aggregation": "none"}, tmp_path)
    assert 'src="chart.svg"' in html and "<details>" in html and "<details open>" not in html
    assert not [w for w in artifact.warnings if "page shell" in w]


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


def _open(chromium, html: Path, width: int, height: int = 800):
    context = chromium.new_context(viewport={"width": width, "height": height})
    context.set_offline(True)
    page = context.new_page()
    page.goto(html.as_uri())
    return context, page


@pytest.mark.integration
def test_view_data_tables_never_break_words_mid_word(chromium, tmp_path: Path) -> None:
    rows = [{"date": f"2026-11-{day:02d}", "service": "web", "region": "North America", "browser": "Firefox",
             "endpoint": "/api/search", "latency_ms": 194.5 + day, "requests": 400 + day, "cpu_pct": 72.5,
             "weekday": "Wednesday", "hour_block": "12-16", "cluster": "prod-eu-1", "error_rate": 0.86}
            for day in range(1, 21)]
    spec = {"kind": "dashboard", "title": "Wide records", "charts": [
        {"kind": "histogram", "title": "Latency distribution", "aggregation": "none"},
        {"kind": "box", "title": "Latency by region", "aggregation": "none"}]}
    artifact = render(rows, spec, "matplotlib", tmp_path)
    context, page = _open(chromium, next(Path(p) for p in artifact.paths if p.endswith(".html")), 1280)
    try:
        page.evaluate("() => { for (const details of document.querySelectorAll('details')) details.open = true; }")
        broken = page.evaluate(MIDWORD)
    finally:
        context.close()
    assert broken == [], f"{len(broken)} mid-word breaks, e.g. {broken[:8]}"


@pytest.mark.integration
@pytest.mark.parametrize("engine", HTML_ENGINES)
def test_table_only_page_settles_readiness_once(chromium, engine: str, tmp_path: Path) -> None:
    artifact = render(ROWS, {"kind": "table", "title": "Requests", "aggregation": "none"}, engine, tmp_path)
    context = chromium.new_context(viewport={"width": 1280, "height": 800})
    context.set_offline(True)
    context.add_init_script(f"({COUNT_READINESS})();")
    page = context.new_page()
    try:
        page.goto(next(Path(p) for p in artifact.paths if p.endswith(".html")).as_uri())
        page.wait_for_function("window.__readiness.status !== 'pending'", timeout=10_000)
        assert page.evaluate("window.__readiness") == {"sets": 1, "status": "fulfilled"}
        assert page.locator("main table tbody tr").count() == len(ROWS)
        assert page.locator("main table").is_visible() and page.locator("[role=alert]").count() == 0
    finally:
        context.close()


@pytest.mark.integration
@pytest.mark.parametrize("engine", ["vega", "matplotlib"])
def test_static_companion_image_fills_a_narrow_page(chromium, engine: str, tmp_path: Path) -> None:
    spec = {"kind": "bar", "title": "Requests by region", "x": "region", "y": "requests", "width": 240}
    artifact = render(ROWS, spec, engine, tmp_path)
    context, page = _open(chromium, next(Path(p) for p in artifact.paths if p.endswith(".html")), 280, 400)
    try:
        page.wait_for_function("[...document.images].every(image => image.complete)")
        left, width, natural = page.evaluate("""() => { const image = document.querySelector('figure img');
          const box = image.getBoundingClientRect(); return [box.left, box.width, image.naturalWidth]; }""")
    finally:
        context.close()
    # Before DASH-3 the figure margins left 160 px. Under 650 px the body margin is 8 px (R1-39).
    # Matplotlib writes SVG sizes in points, so its natural width for a 240 px figure is 230.4 CSS px.
    assert left == 8 and abs(width - natural) < 1 and width >= 230, (left, width, natural)
