"""DASH-owned replay and browser-runtime integrity regressions."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import subprocess
from html.parser import HTMLParser
from io import StringIO
from pathlib import Path

import pytest
from deepviz.models import ChartSpec
from deepviz.render import render

REPO_ROOT = Path(__file__).resolve().parents[3]
RUNTIME_ROOT = Path(os.environ.get("DEEPVIZ_BROWSER_DEPS") or REPO_ROOT)
ROWS = [
    {"label": "Alpha", "amount": 12},
    {"label": "Beta", "amount": 31},
]
MAPPED_ROWS = [
    {"label": "Alpha", "amount": 12, "other": 7},
    {"label": "Beta", "amount": 31, "other": 9},
]
RUNTIMES = {
    "echarts": {
        "url": "https://cdn.jsdelivr.net/npm/echarts@6.1.0/dist/echarts.min.js",
        "asset": Path("node_modules/echarts/dist/echarts.min.js"),
        "integrity": "sha384-C2iskrW/uPW46KzOjrvJIQo4YkV8lkD+QS0CrDN18IIPIpT/g2USu8bTP3nvmIAD",
    },
    "antv": {
        "url": "https://cdn.jsdelivr.net/npm/@antv/g2@5.4.8/dist/g2.min.js",
        "asset": Path("node_modules/@antv/g2/dist/g2.min.js"),
        "integrity": "sha384-+xpweNX0Qy4vJ3jFWDRAsgZg1Fg6Pa43BSf/tAZXwWjJ/euqp/UoGe3F0HE5bHoa",
    },
}


class _Scripts(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.scripts: list[dict[str, str | None]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "script":
            self.scripts.append(dict(attrs))


@pytest.mark.parametrize("engine", ["echarts", "antv"])
def test_browser_runtime_tag_has_reviewed_sri(engine: str, tmp_path: Path) -> None:
    artifact = render(ROWS, {"kind": "bar", "x": "label", "y": "amount"}, engine, tmp_path)
    html_path = next(Path(path) for path in artifact.paths if path.endswith(".html"))
    parser = _Scripts()
    parser.feed(html_path.read_text(encoding="utf-8"))
    runtime = RUNTIMES[engine]
    scripts = [script for script in parser.scripts if script.get("src")]
    assert scripts == [{"src": runtime["url"], "integrity": runtime["integrity"], "crossorigin": "anonymous"}]


@pytest.mark.parametrize("engine", ["echarts", "antv"])
def test_reviewed_sri_matches_the_exact_pinned_runtime_file(engine: str) -> None:
    runtime = RUNTIMES[engine]
    asset = RUNTIME_ROOT / runtime["asset"]
    if not asset.is_file():
        pytest.skip(f"Pinned runtime asset is not installed: {asset}")
    actual = "sha384-" + base64.b64encode(hashlib.sha384(asset.read_bytes()).digest()).decode("ascii")
    assert actual == runtime["integrity"]


@pytest.mark.parametrize("format_name", ["jsonl", "json", "csv", "tsv", "arrow"])
def test_dashboard_replays_adapted_text_and_arrow_rows_for_each_child(
    format_name: str, tmp_path: Path,
) -> None:
    if format_name == "arrow":
        arrow = pytest.importorskip("pyarrow")
        table = arrow.Table.from_pylist(ROWS)
        source = arrow.RecordBatchReader.from_batches(table.schema, table.to_batches())
    else:
        text = {
            "jsonl": "\n".join(json.dumps(row) for row in ROWS),
            "json": json.dumps(ROWS),
            "csv": "label,amount\nAlpha,12\nBeta,31",
            "tsv": "label\tamount\nAlpha\t12\nBeta\t31",
        }
        source = StringIO(text[format_name])
    spec = {
        "kind": "dashboard",
        "format": format_name,
        "x": "label",
        "charts": [{"kind": "bar", "y": "amount"}, {"kind": "line", "y": "amount"}],
    }

    artifact = render(source, spec, "vega", tmp_path)
    manifest_path = next(Path(path) for path in artifact.paths if path.endswith("manifest.json"))
    charts = json.loads(manifest_path.read_text(encoding="utf-8"))["charts"]

    assert [chart["spec"]["x"] for chart in charts] == ["label", "label"]
    assert [chart["spec"]["y"] for chart in charts] == ["amount", "amount"]
    assert [chart["records"] for chart in charts] == [ROWS, ROWS]
    if format_name != "arrow":
        assert not source.closed


def test_dashboard_replay_expands_json_object_root_for_each_child(tmp_path: Path) -> None:
    source = StringIO('{"label":"Alpha","amount":12}')
    spec = {
        "kind": "dashboard",
        "format": "json",
        "x": "label",
        "charts": [{"kind": "bar", "y": "amount"}, {"kind": "line", "y": "amount"}],
    }

    artifact = render(source, spec, "vega", tmp_path)
    manifest_path = next(Path(path) for path in artifact.paths if path.endswith("manifest.json"))
    charts = json.loads(manifest_path.read_text(encoding="utf-8"))["charts"]

    expected = [{"label": "Alpha", "amount": 12}]
    assert [chart["records"] for chart in charts] == [expected, expected]


@pytest.mark.parametrize("engine", ["matplotlib", "plotly", "vega", "echarts", "antv"])
@pytest.mark.parametrize("as_model", [False, True])
def test_dashboard_replay_preserves_child_mappings_and_consumes_once(
    engine: str, as_model: bool, tmp_path: Path,
) -> None:
    seen: list[int] = []

    def source():
        for index, row in enumerate(MAPPED_ROWS):
            seen.append(index)
            yield row

    spec: dict | ChartSpec = {
        "kind": "dashboard",
        "x": "label",
        "aggregation": "none",
        "charts": [{"kind": "bar", "y": "amount"}, {"kind": "line", "y": "other"}],
    }
    if as_model:
        spec = ChartSpec.model_validate(spec)

    artifact = render(source(), spec, engine, tmp_path)
    manifest_path = next(Path(path) for path in artifact.paths if path.endswith("manifest.json"))
    charts = json.loads(manifest_path.read_text(encoding="utf-8"))["charts"]

    assert seen == [0, 1]
    assert [chart["spec"]["x"] for chart in charts] == ["label", "label"]
    assert [chart["spec"]["y"] for chart in charts] == ["amount", "other"]
    assert [chart["records"] for chart in charts] == [MAPPED_ROWS, MAPPED_ROWS]


@pytest.mark.parametrize("engine", ["matplotlib", "plotly", "vega", "echarts", "antv"])
def test_single_chart_still_accepts_text_stream_without_dashboard_replay(
    engine: str, tmp_path: Path,
) -> None:
    source = StringIO("label,amount\nAlpha,12\nBeta,31")
    artifact = render(
        source, {"kind": "bar", "format": "csv", "x": "label", "y": "amount"}, engine, tmp_path,
    )
    manifest_path = next(Path(path) for path in artifact.paths if path.endswith("manifest.json"))
    chart = json.loads(manifest_path.read_text(encoding="utf-8"))["charts"][0]
    assert chart["records"] == ROWS
    assert not source.closed


_SRI_BROWSER_CHECK = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const [root, echartsHtml, antvHtml] = process.argv.slice(1);
const {chromium} = require(path.join(root, 'node_modules', 'playwright'));
const origin = 'https://deepviz-sri.invalid';
const cases = [
  {url: 'https://cdn.jsdelivr.net/npm/echarts@6.1.0/dist/echarts.min.js',
   asset: path.join(root, 'node_modules/echarts/dist/echarts.min.js'), html: echartsHtml},
  {url: 'https://cdn.jsdelivr.net/npm/@antv/g2@5.4.8/dist/g2.min.js',
   asset: path.join(root, 'node_modules/@antv/g2/dist/g2.min.js'), html: antvHtml},
];
async function main() {
  const browser = await chromium.launch({headless: true});
  try {
    for (const item of cases) {
      const context = await browser.newContext();
      await context.setOffline(true);
      const page = await context.newPage();
      const errors = [], unexpected = [], loaded = [];
      page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
      page.on('pageerror', error => errors.push(String(error)));
      page.on('requestfailed', request => errors.push(request.url() + ': ' + request.failure()?.errorText));
      await context.route('**/*', async route => {
        const url = route.request().url();
        if (url === origin + '/chart.html') {
          return route.fulfill({status: 200, body: fs.readFileSync(item.html), contentType: 'text/html'});
        }
        if (url === origin + '/favicon.ico') {
          return route.fulfill({status: 204, body: ''});
        }
        if (url === item.url) {
          loaded.push(item.url);
          return route.fulfill({status: 200, body: fs.readFileSync(item.asset),
            contentType: 'application/javascript', headers: {'Access-Control-Allow-Origin': '*'}});
        }
        unexpected.push(url);
        return route.abort('blockedbyclient');
      });
      await page.goto(origin + '/chart.html', {waitUntil: 'load'});
      const ready = await page.evaluate(async () => {
        try { await window.deepvizReady; return 'fulfilled'; }
        catch (error) { return 'rejected: ' + error; }
      });
      assert.equal(ready, 'fulfilled', item.url);
      assert.deepEqual(loaded, [item.url]);
      assert.deepEqual(errors, []);
      assert.deepEqual(unexpected, []);
      await context.close();
    }
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
"""


def test_pinned_runtime_sri_tags_load_in_an_offline_browser_with_cors(tmp_path: Path) -> None:
    node = shutil.which("node")
    playwright = RUNTIME_ROOT / "node_modules" / "playwright"
    if node is None or not playwright.is_dir():
        pytest.skip("Browser check needs Node and the existing Playwright npm package")
    html_paths = []
    for engine in ("echarts", "antv"):
        artifact = render(ROWS, {"kind": "bar", "x": "label", "y": "amount"}, engine, tmp_path / engine)
        html_paths.append(str(next(Path(path) for path in artifact.paths if path.endswith(".html"))))
    result = subprocess.run(
        [node, "-e", _SRI_BROWSER_CHECK, str(RUNTIME_ROOT), *html_paths],
        check=False,
        capture_output=True,
        text=True,
        timeout=90,
    )
    assert result.returncode == 0, result.stderr
