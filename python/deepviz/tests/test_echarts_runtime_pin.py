"""Real ECharts 6.1.0 runtime check of Python HTML artifacts (pin from issue #57).

The pinned bytes are fulfilled locally at the exact CDN URL; this is not a CDN-health check.
Skips unless Node plus an existing node_modules with playwright and echarts 6.1.0 is found.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import get_args

import pytest
from deepviz.engines import ECHARTS_URL
from deepviz.models import ChartKind
from deepviz.render import render

REPO = Path(__file__).resolve().parents[3]
KINDS = [kind for kind in get_args(ChartKind) if kind != "dashboard"]
ROWS = [
    {"label": "Alpha", "amount": 12, "group": "north", "radius": 4},
    {"label": "Beta", "amount": 31, "group": "south", "radius": 9},
    {"label": "Gamma", "amount": 7, "group": "north", "radius": 16},
]


def _tools() -> Path | None:
    candidates = [REPO, Path(sys.executable).resolve().parents[2]]
    for directory in candidates:
        package = directory / "node_modules/echarts/package.json"
        if (directory / "node_modules/playwright/package.json").is_file() and package.is_file():
            if json.loads(package.read_text(encoding="utf-8")).get("version") == "6.1.0":
                return directory
    return None


def test_python_echarts_pin_matches_reviewed_runtime() -> None:
    assert ECHARTS_URL == "https://cdn.jsdelivr.net/npm/echarts@6.1.0/dist/echarts.min.js"


def test_every_kind_and_dashboard_render_with_pinned_echarts_runtime(tmp_path: Path) -> None:
    tools = _tools()
    if shutil.which("node") is None or tools is None:
        pytest.skip("Real ECharts check needs existing Node, Playwright/Chromium and echarts 6.1.0; no install")
    pages: list[str] = []
    for kind in KINDS:
        rows = ROWS
        spec: dict = {"kind": kind, "x": "label", "y": "amount", "title": kind, "aggregation": "none",
                      "width": 480, "height": 320}
        if kind in {"scatter", "bubble", "geo"}:
            rows = [{"label": -73, "amount": 40, "radius": 4}, {"label": 2, "amount": 49, "radius": 9}]
            spec["size"] = "radius"
        if kind == "heatmap":
            spec.update(y="group", color="amount")
        artifact = render(rows, spec, "echarts", tmp_path / kind)
        pages.append(next(path for path in artifact.paths if path.endswith(".html")))
    dashboard = render(ROWS, {"kind": "dashboard", "title": "Dashboard", "columns": 2, "charts": [
        {"kind": "bar", "x": "label", "y": "amount"}, {"kind": "line", "x": "label", "y": "amount"},
        {"kind": "pie", "x": "label", "y": "amount"}, {"kind": "table"}]}, "echarts", tmp_path / "dashboard")
    pages.append(next(path for path in dashboard.paths if path.endswith(".html")))
    output = tmp_path / "echarts-runtime.json"
    subprocess.run(["node", str(REPO / "tests/browser/echarts-runtime.cjs"), str(tools), str(output), *pages],
                   check=True, timeout=300)
    results = json.loads(output.read_text(encoding="utf-8"))["results"]
    assert len(results) == len(pages)
    for name, result in zip([*KINDS, "dashboard"], results, strict=True):
        assert result["ready"] == "resolved", (name, result["ready"])
        assert not result["errors"] and not result["unexpected"], (name, result)
        drawn = [chart for chart in result["charts"] if chart["graphics"]]
        if name == "table":  # D-015: the page shell draws the table kind as an HTML table
            assert result["charts"] == [], result["charts"]
            continue
        assert drawn, (name, result["charts"])
        if name == "dashboard":
            assert len(drawn) == 3, result["charts"]  # D-015: the shell draws the table panel
            page = Path(pages[-1]).read_text(encoding="utf-8")
            assert "<td>Alpha</td>" in page and "<td>12</td>" in page
