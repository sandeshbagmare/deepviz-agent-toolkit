"""Python render() and the built npm buildRendererSpec resolve dashboard children alike.

Python render() fills every dashboard child key the caller did not set (x, y, color, size,
data_path, format, aggregation, max_points, theme) from the parent and sizes unsized children
to the parent grid. The npm package must produce the same child specs and records.

Run npm ci and npm run build at the repository root first. DEEPVIZ_TS_PACKAGE_ROOT may point
at another worktree's packages/deepviz directory. Missing prerequisites FAIL, never skip.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
from deepviz import render

ROOT = Path(__file__).resolve().parents[1]

NODE_RUNNER = r"""
import {readFileSync} from 'node:fs';
import {buildRendererSpec} from '@deepviz/agent-toolkit';

const cases = JSON.parse(readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(cases.map(({id, data, spec}) => ({
  id,
  children: buildRendererSpec(data, spec, 'echarts').children.map(child => ({
    spec: child.chart_spec, records: child.normalized.records, strategy: child.normalized.strategy,
  })),
}))));
"""

ROWS = [
    {"region": "North", "channel": "Web", "revenue": 120, "orders": 12},
    {"region": "North", "channel": "Store", "revenue": 95, "orders": 7},
    {"region": "South", "channel": "Web", "revenue": 140, "orders": 15},
    {"region": "South", "channel": "Store", "revenue": 60, "orders": 4},
    {"region": "East", "channel": "Web", "revenue": 88, "orders": 9},
    {"region": "East", "channel": "Store", "revenue": 132, "orders": 11},
    {"region": "West", "channel": "Web", "revenue": 75, "orders": 6},
    {"region": "West", "channel": "Store", "revenue": 101, "orders": 10},
]

CASES: list[dict[str, Any]] = [
    {
        "id": "parent-fills-unset-child-keys",
        "data": ROWS,
        "spec": {"kind": "dashboard", "theme": "dark", "x": "region", "y": "orders", "aggregation": "max",
                 "max_points": 50, "charts": [{"kind": "bar", "title": "Orders"}, {"kind": "pie", "title": "Share"}]},
    },
    {
        "id": "explicit-child-keys-win-including-defaults",
        "data": ROWS,
        "spec": {"kind": "dashboard", "theme": "dark", "x": "region", "y": "orders", "aggregation": "max",
                 "charts": [{"kind": "bar", "y": "revenue", "aggregation": "sum", "theme": "light"},
                            {"kind": "bar", "aggregation": "auto"}]},
    },
    {
        "id": "unsized-children-share-the-grid",
        "data": ROWS,
        "spec": {"kind": "dashboard", "width": 1100, "height": 700, "columns": 2,
                 "charts": [{"kind": "bar", "x": "region", "y": "revenue"},
                            {"kind": "bar", "x": "region", "y": "orders"},
                            {"kind": "bar", "x": "region", "y": "revenue", "width": 600, "height": 300}]},
    },
    {
        "id": "columns-capped-by-child-count",
        "data": ROWS,
        "spec": {"kind": "dashboard", "columns": 3, "charts": [{"kind": "bar", "x": "region", "y": "revenue"}]},
    },
    {
        "id": "nested-data-path",
        "data": {"page": {"items": ROWS}},
        "spec": {"kind": "dashboard", "data_path": "page.items", "x": "channel", "y": "revenue",
                 "aggregation": "sum", "charts": [{"kind": "bar"}, {"kind": "pie", "x": "region"}]},
    },
]


@pytest.fixture(scope="session")
def node_children() -> dict[str, list[dict[str, Any]]]:
    node = shutil.which("node")
    if node is None:
        pytest.fail("Render parity requires Node >=22; install Node or select -m 'not integration'.")
    package_root = Path(os.environ.get("DEEPVIZ_TS_PACKAGE_ROOT", ROOT / "packages" / "deepviz")).resolve()
    if "DEEPVIZ_TS_PACKAGE_ROOT" not in os.environ and not (package_root / "package.json").is_file():
        pytest.skip("TypeScript package packages/deepviz is not on this checkout")
    if not (package_root / "dist" / "index.js").is_file():
        pytest.fail(f"Render parity needs the built @deepviz/agent-toolkit package at {package_root}. "
                    "Run npm ci and npm run build at the repository root, or set DEEPVIZ_TS_PACKAGE_ROOT.")
    completed = subprocess.run(
        [node, "--input-type=module", "--eval", NODE_RUNNER],
        input=json.dumps([{"id": case["id"], "data": case["data"], "spec": case["spec"]} for case in CASES]),
        text=True,
        encoding="utf-8",
        capture_output=True,
        cwd=package_root,
        timeout=120,
        check=False,
    )
    assert completed.returncode == 0, f"Node stderr:\n{completed.stderr}\nstdout:\n{completed.stdout}"
    return {result["id"]: result["children"] for result in json.loads(completed.stdout)}


def _python_children(case: dict[str, Any], output_dir: Path) -> list[dict[str, Any]]:
    artifact = render(case["data"], case["spec"], "echarts", output_dir=output_dir)
    manifest_path = next(Path(path) for path in artifact.paths if path.endswith("manifest.json"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return [{"spec": chart["spec"], "records": chart["records"], "strategy": chart["strategy"]}
            for chart in manifest["charts"]]


@pytest.mark.integration
@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_npm_dashboard_children_resolve_like_python_render(
    case: dict[str, Any], node_children: dict[str, list[dict[str, Any]]], tmp_path: Path
) -> None:
    expected = _python_children(case, tmp_path)
    actual = node_children[case["id"]]
    assert [child["spec"] for child in actual] == [child["spec"] for child in expected]
    assert [child["records"] for child in actual] == [child["records"] for child in expected]
    assert [child["strategy"] for child in actual] == [child["strategy"] for child in expected]
