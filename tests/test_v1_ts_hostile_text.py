"""The npm package shows hostile titles and labels as literal text and runs none of them (T15).

`render()` in @deepviz/agent-toolkit returns an HTML page for the vega, echarts, antv, plotly and
svg engines; the svg engine also returns its chart as SVG markup. Each case puts one of the existing
payload constants (`test_n17_boundaries.ATTACK` and `test_n09_static_semantics.HOSTILE`, imported
by name as the Python-page test of #134 does) into the title, the description, the category labels
and the series names of a bar chart, and of a dashboard with a bar child and a table child. A plain
twin of each case replaces every markup character of the payload with a letter, so the two pages
differ only where escaping matters.

Static checks: the page markup holds no unescaped payload, no event-handler attribute and only the
package's own script elements; the inline script holds no markup or line-separator character; the
title, headings, description and table cells hold the payload as text; the svg engine's chart
passes n09's `assert_svg_inert` and keeps the labels as text.

Chromium checks (Node Playwright from the repository's node_modules; the page, the standalone SVG
and the pinned runtimes are served locally and every other request is aborted): nothing opens a
dialog, raises a page or console error, reports a CSP violation, calls a trapped dialog function,
adds an event-handler attribute, requests another URL or navigates away, and the page has no window
global, link or risky element that its twin lacks. The title and labels appear as text, in the DOM
or drawn on a canvas, as often as the twin's.

Run npm ci, npm run build and `npx playwright install chromium` at the repository root first.
DEEPVIZ_TS_PACKAGE_ROOT may point at another worktree's packages/deepviz directory. Missing
prerequisites FAIL, never skip. Failure messages never quote a payload; the full observations are
written to the pytest temporary directory named in the message.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python" / "deepviz" / "tests"))

from test_n09_static_semantics import HOSTILE as N09_HOSTILE  # noqa: E402
from test_n09_static_semantics import assert_svg_inert, svg_text  # noqa: E402
from test_n17_boundaries import ATTACK  # noqa: E402

pytestmark = pytest.mark.integration

PAYLOADS = {"n17-attack": ATTACK, "n09-hostile": N09_HOSTILE}
ENGINES = ("vega", "echarts", "antv", "plotly", "svg")
LAYOUTS = ("chart", "dashboard")
CANVAS_ENGINES = frozenset({"echarts", "antv"})
ORIGIN = "https://deepviz-ts-t15.invalid"
MARKUP = frozenset("<>&\"'`=\\")
RISKY_TAGS = frozenset({
    "a", "animate", "audio", "base", "button", "embed", "foreignobject", "form", "frame", "iframe", "image",
    "img", "input", "link", "math", "meta", "object", "script", "set", "style", "svg", "template",
    "textarea", "use", "video",
})
OBSERVATIONS = ("pageErrors", "consoleErrors", "dialogs", "unexpected", "csp", "trapped", "handlers")

NODE_RUNNER = r"""
import {existsSync, readFileSync, writeFileSync} from 'node:fs';
import {join, resolve} from 'node:path';
import {defaultAssets, render} from '@deepviz/agent-toolkit';

const [requestFile, responseFile] = process.argv.slice(-2);
const {mode, origin, cases} = JSON.parse(readFileSync(requestFile, 'utf8'));
const pageUrl = `${origin}/index.html`;
const svgUrl = `${origin}/chart.svg`;

function runtime(url) {
  const match = /^https:\/\/cdn\.jsdelivr\.net\/npm\/((?:@[^@/]+\/)?[^@/]+)@([^/]+)\/(.+)$/.exec(url);
  if (!match) throw new Error(`unexpected runtime URL ${url}`);
  const [, name, version, file] = match;
  for (const root of [process.cwd(), resolve(process.cwd(), '..'), resolve(process.cwd(), '..', '..')]) {
    const manifest = join(root, 'node_modules', name, 'package.json');
    if (!existsSync(manifest)) continue;
    const installed = JSON.parse(readFileSync(manifest, 'utf8')).version;
    if (installed !== version) throw new Error(`${name} ${installed} is installed but the page pins ${version}`);
    return readFileSync(join(root, 'node_modules', name, file));
  }
  throw new Error(`${name} is not installed; run npm ci at the repository root`);
}

function observe() {
  const state = {csp: [], drawn: [], trapped: []};
  Object.defineProperty(window, '__deepvizT15', {value: state});
  document.addEventListener('securitypolicyviolation', event => state.csp.push(event.violatedDirective));
  for (const name of ['alert', 'confirm', 'prompt', 'print']) window[name] = () => { state.trapped.push(name); };
  for (const type of [window.CanvasRenderingContext2D, window.OffscreenCanvasRenderingContext2D]) {
    if (!type) continue;
    for (const name of ['fillText', 'strokeText']) {
      const original = type.prototype[name];
      type.prototype[name] = function (...args) {
        state.drawn.push(String(args[0]));
        return Reflect.apply(original, this, args);
      };
    }
  }
}

function snapshot() {
  const text = [];
  const walker = document.createTreeWalker(document.documentElement, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const parent = node.parentNode ? node.parentNode.nodeName.toLowerCase() : '';
    if (parent !== 'script' && parent !== 'style') text.push(node.nodeValue);
  }
  const tags = {}, handlers = [], links = [];
  for (const element of document.getElementsByTagName('*')) {
    const tag = element.localName.toLowerCase();
    tags[tag] = (tags[tag] || 0) + 1;
    for (const attribute of element.attributes) {
      const name = attribute.name.toLowerCase();
      if (name.startsWith('on')) handlers.push(`${tag} ${name}`);
      if (['href', 'xlink:href', 'src', 'action', 'formaction', 'srcdoc', 'data'].includes(name)) links.push(attribute.value);
    }
  }
  const state = window.__deepvizT15 || {csp: [], drawn: [], trapped: []};
  return {title: document.title, text, tags, handlers, links, globals: Object.getOwnPropertyNames(window),
    url: location.href, ready: globalThis.deepvizReady === true,
    renderErrors: Array.isArray(globalThis.deepvizErrors) ? globalThis.deepvizErrors.length : -1,
    csp: state.csp, drawn: state.drawn, trapped: state.trapped};
}

async function visit(browser, url, routes, waitForReady) {
  const seen = {pageErrors: [], consoleErrors: [], dialogs: [], unexpected: []};
  const context = await browser.newContext({viewport: {width: 1280, height: 900}, deviceScaleFactor: 1,
    locale: 'en-US', timezoneId: 'UTC'});
  try {
    await context.addInitScript(observe);
    await context.route('**/*', route => {
      const target = route.request().url();
      const served = routes.get(target);
      if (served) {
        return route.fulfill({status: 200, contentType: served[0], body: served[1],
          headers: {'Access-Control-Allow-Origin': '*'}});
      }
      if (target === `${origin}/favicon.ico`) return route.fulfill({status: 204});
      seen.unexpected.push(target);
      return route.abort('blockedbyclient');
    });
    const page = await context.newPage();
    page.on('pageerror', error => seen.pageErrors.push(String(error)));
    page.on('console', message => { if (message.type() === 'error') seen.consoleErrors.push(message.text()); });
    page.on('dialog', dialog => { seen.dialogs.push(dialog.type()); dialog.dismiss().catch(() => {}); });
    await page.goto(url, {waitUntil: 'load'});
    if (waitForReady) await page.waitForFunction(() => globalThis.deepvizReady === true, null, {timeout: 20000});
    await page.waitForTimeout(300);
    Object.assign(seen, await page.evaluate(snapshot));
  } catch (error) {
    seen.failure = String(error);
  } finally {
    await context.close();
  }
  return seen;
}

const results = cases.map(({id, engine, data, spec}) => {
  const artifact = render(data, spec, engine);
  const markup = engine === 'svg' && spec.kind !== 'dashboard' ? String(artifact.renderer_spec.spec.svg) : null;
  return {id, html: artifact.html, svg: markup === null ? null : markup.slice(0, markup.indexOf('</svg>') + 6)};
});
const response = {assets: {...defaultAssets}, cases: results};
if (mode === 'browse') {
  const {chromium} = await import('playwright');
  const runtimes = Object.values(defaultAssets).map(url => [url, ['text/javascript', runtime(url)]]);
  const browser = await chromium.launch({headless: true});
  try {
    for (const result of results) {
      const page = new Map([[pageUrl, ['text/html; charset=utf-8', result.html]], ...runtimes]);
      result.page = await visit(browser, pageUrl, page, true);
      if (result.svg !== null) {
        result.document = await visit(browser, svgUrl, new Map([[svgUrl, ['image/svg+xml', result.svg]]]), false);
      }
    }
  } finally {
    await browser.close();
  }
}
writeFileSync(responseFile, JSON.stringify(response));
"""


def plain_twin(text: str) -> str:
    """Replace each character that can open markup, end an attribute or escape a string."""
    return "".join("x" if char in MARKUP else char for char in text)


def case_id(payload: str, engine: str, layout: str, variant: str) -> str:
    return f"{payload}-{engine}-{layout}-{variant}"


def _case(payload: str, engine: str, layout: str, variant: str) -> dict[str, Any]:
    label = PAYLOADS[payload] if variant == "hostile" else plain_twin(PAYLOADS[payload])
    bar = {"kind": "bar", "x": "region", "y": "orders", "color": "channel", "aggregation": "none", "title": label}
    if layout == "chart":
        spec: dict[str, Any] = {**bar, "description": label}
    else:
        spec = {"kind": "dashboard", "title": label, "description": label, "columns": 2,
                "charts": [bar, {"kind": "table", "title": label}]}
    data = [
        {"region": label, "channel": label, "orders": 7},
        {"region": "North", "channel": label, "orders": 19},
        {"region": label, "channel": "Web", "orders": 11},
        {"region": "North", "channel": "Web", "orders": 5},
    ]
    return {"id": case_id(payload, engine, layout, variant), "engine": engine, "spec": spec, "data": data}


CASES = [_case(payload, engine, layout, variant) for payload in PAYLOADS for engine in ENGINES
         for layout in LAYOUTS for variant in ("hostile", "twin")]


def _run_node(mode: str, out_dir: Path) -> dict[str, Any]:
    node = shutil.which("node")
    if node is None:
        pytest.fail("T15 for the npm package needs Node 22 or later on PATH.")
    package_root = Path(os.environ.get("DEEPVIZ_TS_PACKAGE_ROOT", ROOT / "packages" / "deepviz")).resolve()
    if "DEEPVIZ_TS_PACKAGE_ROOT" not in os.environ and not (package_root / "package.json").is_file():
        pytest.skip("TypeScript package packages/deepviz is not on this checkout")
    if not (package_root / "dist" / "index.js").is_file():
        pytest.fail(f"T15 needs the built @deepviz/agent-toolkit package at {package_root}. "
                    "Run npm ci and npm run build at the repository root, or set DEEPVIZ_TS_PACKAGE_ROOT.")
    request = out_dir / f"{mode}-request.json"
    response = out_dir / f"{mode}-response.json"
    output = out_dir / f"{mode}-node-output.txt"
    request.write_text(json.dumps({"mode": mode, "origin": ORIGIN, "cases": CASES}), encoding="utf-8")
    completed = subprocess.run(
        [node, "--input-type=module", "--eval", NODE_RUNNER, str(request), str(response)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=package_root,
        timeout=900, check=False,
    )
    output.write_text(completed.stdout + completed.stderr, encoding="utf-8")
    if completed.returncode != 0 or not response.is_file():
        pytest.fail(f"The Node runner ({mode}) exited with {completed.returncode}; its output is in {output}. "
                    "Run npm ci, npm run build and npx playwright install chromium at the repository root.")
    result = json.loads(response.read_text(encoding="utf-8"))
    return {"assets": result["assets"], "cases": {case["id"]: case for case in result["cases"]}, "dump": str(response)}


@pytest.fixture(scope="module")
def rendered(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    return _run_node("render", tmp_path_factory.mktemp("ts-t15-render"))


@pytest.fixture(scope="module")
def browsed(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    return _run_node("browse", tmp_path_factory.mktemp("ts-t15-browse"))


class _Markup(HTMLParser):
    """Element counts, script attributes, event-handler attributes and text per enclosing element."""

    VOID = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
                      "track", "wbr"})

    def __init__(self, markup: str) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: Counter[str] = Counter()
        self.scripts: list[dict[str, str | None]] = []
        self.handlers = 0
        self.text: dict[str, list[str]] = {}
        self._open: list[str] = []
        self.feed(markup)
        self.close()

    def _start(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags[tag] += 1
        self.handlers += sum(1 for name, _ in attrs if name.startswith("on"))
        if tag == "script":
            self.scripts.append(dict(attrs))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._start(tag, attrs)
        if tag not in self.VOID:
            self._open.append(tag)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._start(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if tag in self._open:
            while self._open.pop() != tag:
                pass

    def handle_data(self, data: str) -> None:
        self.text.setdefault(self._open[-1] if self._open else "", []).append(data)

    def shown(self, needle: str) -> int:
        return sum(chunk.count(needle) for tag, chunks in self.text.items() if tag not in {"script", "style"}
                   for chunk in chunks)


def _markup_problems(hostile_html: str, twin_html: str, label: str, twin: str, assets: set[str]) -> list[str]:
    hostile, plain = _Markup(hostile_html), _Markup(twin_html)
    problems = []
    if label in hostile_html:
        problems.append("the payload appears unescaped in the page markup")
    if hostile.handlers:
        problems.append(f"{hostile.handlers} event-handler attributes")
    differing = sorted(tag for tag in set(hostile.tags) | set(plain.tags) if hostile.tags[tag] != plain.tags[tag])
    if differing:
        problems.append(f"element counts differ from the twin for {', '.join(differing)}")
    sources = [script.get("src") for script in hostile.scripts]
    if sources != [script.get("src") for script in plain.scripts]:
        problems.append("the script elements differ from the twin's")
    if any(not script.get("nonce") for script in hostile.scripts):
        problems.append("a script element has no nonce")
    if sum(1 for source in sources if source is None) != 1:
        problems.append("the page does not have exactly one inline script")
    if not {source for source in sources if source is not None} <= assets:
        problems.append("a script loads a URL that is not a pinned runtime")
    code = "".join(hostile.text.get("script", []))
    if any(char in code for char in ("<", "\u2028", "\u2029")):
        problems.append("the inline script holds a markup or line-separator character")
    if hostile.text.get("title", [])[:1] != [label] or plain.text.get("title", [])[:1] != [twin]:
        problems.append("the page title is not the spec title as text")
    if hostile.text.get("h1") != [label]:
        problems.append("the h1 is not the spec title as text")
    headings = len(plain.text.get("h2", []))
    if headings == 0 or hostile.text.get("h2") != [label] * headings:
        problems.append("the panel headings are not the chart titles as text")
    if label not in hostile.text.get("p", []):
        problems.append("the description is not shown as text")
    cells, twin_cells = hostile.text.get("td", []).count(label), plain.text.get("td", []).count(twin)
    if cells != twin_cells or twin_cells < 4:
        problems.append(f"table cells hold the payload {cells} times and the twin {twin_cells} times")
    shown, twin_shown = hostile.shown(label), plain.shown(twin)
    if shown != twin_shown:
        problems.append(f"the markup shows the payload as text {shown} times and the twin {twin_shown} times")
    return problems


def _count(chunks: list[str], needle: str) -> int:
    return sum(chunk.count(needle) for chunk in chunks)


def _browser_problems(hostile: dict[str, Any], plain: dict[str, Any], label: str, twin: str, url: str,
                      canvas: bool, ready: bool) -> list[str]:
    problems = []
    for name, observed in (("page", hostile), ("twin", plain)):
        if observed.get("failure"):
            problems.append(f"the {name} did not finish loading")
            continue
        problems += [f"{name}: {len(observed[key])} {key}" for key in OBSERVATIONS if observed[key]]
        if ready and (not observed["ready"] or observed["renderErrors"] != 0):
            problems.append(f"{name}: not ready, or the page reported render errors")
        if observed["url"] != url:
            problems.append(f"{name}: navigated away from the artifact")
    if problems:
        return problems
    problems += [f"{tag} elements: {hostile['tags'].get(tag, 0)} against the twin's {plain['tags'].get(tag, 0)}"
                 for tag in sorted(RISKY_TAGS) if hostile["tags"].get(tag, 0) != plain["tags"].get(tag, 0)]
    extra = set(hostile["globals"]) - set(plain["globals"])
    if extra:
        problems.append(f"{len(extra)} window globals that the twin lacks")
    if set(hostile["links"]) - set(plain["links"]):
        problems.append("a link or source URL that the twin lacks")
    if hostile["title"] != label or plain["title"] != twin:
        problems.append("the document title is not the spec title as text")
    shown, twin_shown = _count(hostile["text"], label), _count(plain["text"], twin)
    if shown != twin_shown or twin_shown == 0:
        problems.append(f"the payload is shown as text {shown} times and the twin {twin_shown} times")
    if canvas and any(label in text for text in hostile["drawn"]) != any(twin in text for text in plain["drawn"]):
        problems.append("the canvas text differs from the twin's")
    return problems


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("payload", list(PAYLOADS))
def test_ts_page_markup_keeps_hostile_titles_and_labels_escaped(
    payload: str, engine: str, layout: str, rendered: dict[str, Any]
) -> None:
    label = PAYLOADS[payload]
    problems = _markup_problems(rendered["cases"][case_id(payload, engine, layout, "hostile")]["html"],
                                rendered["cases"][case_id(payload, engine, layout, "twin")]["html"],
                                label, plain_twin(label), set(rendered["assets"].values()))
    assert not problems, f"{'; '.join(problems)} (artifacts: {rendered['dump']})"


@pytest.mark.parametrize("payload", list(PAYLOADS))
def test_ts_svg_chart_is_inert_and_keeps_labels_as_text(payload: str, rendered: dict[str, Any]) -> None:
    label, twin = PAYLOADS[payload], plain_twin(PAYLOADS[payload])
    svg = rendered["cases"][case_id(payload, "svg", "chart", "hostile")]["svg"]
    twin_svg = rendered["cases"][case_id(payload, "svg", "chart", "twin")]["svg"]
    assert label not in svg, f"the payload appears unescaped in the SVG markup (artifacts: {rendered['dump']})"
    assert_svg_inert(svg)
    shown, twin_shown = svg_text(svg).count(label), svg_text(twin_svg).count(twin)
    assert shown == twin_shown > 0, f"the SVG holds the payload as text {shown} times and the twin {twin_shown} times"


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("payload", list(PAYLOADS))
def test_ts_page_shows_hostile_titles_and_labels_literally_and_runs_nothing(
    payload: str, engine: str, layout: str, browsed: dict[str, Any]
) -> None:
    label = PAYLOADS[payload]
    problems = _browser_problems(browsed["cases"][case_id(payload, engine, layout, "hostile")]["page"],
                                 browsed["cases"][case_id(payload, engine, layout, "twin")]["page"],
                                 label, plain_twin(label), f"{ORIGIN}/index.html", engine in CANVAS_ENGINES, True)
    assert not problems, f"{'; '.join(problems)} (observations: {browsed['dump']})"


@pytest.mark.parametrize("payload", list(PAYLOADS))
def test_ts_svg_chart_opened_as_a_document_runs_nothing(payload: str, browsed: dict[str, Any]) -> None:
    label = PAYLOADS[payload]
    problems = _browser_problems(browsed["cases"][case_id(payload, "svg", "chart", "hostile")]["document"],
                                 browsed["cases"][case_id(payload, "svg", "chart", "twin")]["document"],
                                 label, plain_twin(label), f"{ORIGIN}/chart.svg", False, False)
    assert not problems, f"{'; '.join(problems)} (observations: {browsed['dump']})"
