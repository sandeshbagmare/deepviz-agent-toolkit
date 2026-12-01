"""DASH v1.0.0 page-shell findings as tests; red until the Wave 2 shell lands.

V1: one clear title. V10: "View data" headers and cells never break mid-word.
V11: page-wide notes (the jsDelivr network note) appear once per page.
"""
from __future__ import annotations

import os
from html.parser import HTMLParser
from pathlib import Path

import pytest
from deepviz.render import render

ENGINES = ["plotly", "vega", "echarts", "antv", "matplotlib"]
ROWS = [{"region": "North", "requests": 7, "latency_ms": 120.5},
        {"region": "South", "requests": 19, "latency_ms": 98.25},
        {"region": "East", "requests": 31, "latency_ms": 143.0}]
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


def _page(engine: str, spec: dict, tmp_path: Path) -> _Page:
    artifact = render(ROWS, spec, engine, tmp_path)
    html = next(Path(p) for p in artifact.paths if p.endswith(".html"))
    page = _Page()
    page.feed(html.read_text(encoding="utf-8"))
    return page


@pytest.mark.parametrize("engine", ENGINES)
def test_single_chart_page_shows_its_title_in_one_heading(engine: str, tmp_path: Path) -> None:
    spec = {"kind": "bar", "title": "Requests by region", "x": "region", "y": "requests", "aggregation": "none"}
    page = _page(engine, spec, tmp_path)
    assert page.headings.count("Requests by region") == 1, page.headings


@pytest.mark.parametrize("engine", ["echarts", "antv"])
def test_dashboard_states_the_network_note_once(engine: str, tmp_path: Path) -> None:
    spec = {"kind": "dashboard", "title": "Service health", "charts": [
        {"kind": "bar", "title": f"Panel {i}", "x": "region", "y": "requests"} for i in range(3)]}
    page = _page(engine, spec, tmp_path)
    assert "".join(page.text).count("requires network access") == 1


@pytest.mark.integration
def test_view_data_tables_never_break_words_mid_word(tmp_path: Path) -> None:
    if os.environ.get("DEEPVIZ_BROWSER_TESTS") != "1":
        pytest.skip("Set DEEPVIZ_BROWSER_TESTS=1 to run local Chromium checks")
    sync_playwright = pytest.importorskip(
        "playwright.sync_api", reason="DEEPVIZ_BROWSER_TESTS is set but Python playwright is not installed"
    ).sync_playwright
    rows = [{"date": f"2026-11-{day:02d}", "service": "web", "region": "North America", "browser": "Firefox",
             "endpoint": "/api/search", "latency_ms": 194.5 + day, "requests": 400 + day, "cpu_pct": 72.5,
             "weekday": "Wednesday", "hour_block": "12-16", "cluster": "prod-eu-1", "error_rate": 0.86}
            for day in range(1, 21)]
    spec = {"kind": "dashboard", "title": "Wide records", "charts": [
        {"kind": "histogram", "title": "Latency distribution", "x": "latency_ms", "aggregation": "none"},
        {"kind": "box", "title": "Latency by region", "x": "region", "y": "latency_ms", "aggregation": "none"}]}
    artifact = render(rows, spec, "matplotlib", tmp_path)
    html = next(Path(p) for p in artifact.paths if p.endswith(".html"))
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            page.goto(html.as_uri())
            page.evaluate("() => { for (const details of document.querySelectorAll('details')) details.open = true; }")
            broken = page.evaluate(MIDWORD)
        finally:
            browser.close()
    assert broken == [], f"{len(broken)} mid-word breaks, e.g. {broken[:8]}"
