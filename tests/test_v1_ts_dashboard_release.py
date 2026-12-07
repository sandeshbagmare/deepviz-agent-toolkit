"""Actual current Python manifests versus the same checkout's built public npm API."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib.request import url2pathname

import deepviz
import pytest
from deepviz import ChartSpec, render
from deepviz.render import render as render_function

ROOT = Path(__file__).resolve().parents[1]
IDS = ["inherit", "explicit-defaults", "size-color", "paths-counts", "null-path",
       "capped-columns", "minimum", "validated", "single"]
RUNNER = """
import {buildRendererSpec,validateSpec} from '@deepviz/agent-toolkit';
import {cases} from './test/v1-ts-dashboard-release-fixtures.mjs';
const results=cases.map(item=>{try {
  const result=buildRendererSpec(item.data,item.validated?validateSpec(item.spec):item.spec,'echarts');
  return {...item,actual:(result.children.length?result.children:[result]).map(c=>({
    spec:c.chart_spec,records:c.normalized.records,strategy:c.normalized.strategy,input_count:c.normalized.input_count,
    output_count:c.normalized.records.length})),input_count:result.normalized.input_count};
} catch(error) {return {...item,error:String(error)};}});
console.log(JSON.stringify({node:process.version,imported:import.meta.resolve('@deepviz/agent-toolkit'),results}));
"""


@pytest.fixture(scope="module")
def dashboard_cases() -> dict[str, Any]:
    node = shutil.which("node")
    assert node, "Node is required; missing runtime is not a parity skip"
    built = ROOT / "packages/deepviz/dist/index.js"
    assert built.is_file(), "npm ci and npm run build must run in this checkout first"
    assert Path(deepviz.__file__).resolve().is_relative_to(ROOT)
    completed = subprocess.run([node, "--input-type=module", "--eval", RUNNER],
                               cwd=ROOT / "packages/deepviz", capture_output=True, text=True,
                               encoding="utf-8", timeout=120, check=False)
    assert completed.returncode == 0, completed.stderr
    evidence = json.loads(completed.stdout)
    assert Path(url2pathname(urlparse(evidence["imported"]).path)).resolve() == built.resolve()
    render_path = Path(render_function.__code__.co_filename).resolve()
    assert render_path.is_relative_to(ROOT)
    evidence.update(python=sys.version, python_import=deepviz.__file__, python_render=str(render_path),
                    python_render_sha256=hashlib.sha256(render_path.read_bytes()).hexdigest(),
                    source=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip())
    print({"python": sys.version, "python_import": deepviz.__file__, "node": evidence["node"],
           "node_import": evidence["imported"], "built_sha256": hashlib.sha256(built.read_bytes()).hexdigest()})
    (ROOT / "artifacts").mkdir(exist_ok=True)
    (ROOT / "artifacts/ts-dashboard-parity.json").write_text(json.dumps(evidence, ensure_ascii=False), encoding="utf-8")
    assert {case["id"] for case in evidence["results"]} == set(IDS)
    return {case["id"]: case for case in evidence["results"]}


@pytest.mark.integration
@pytest.mark.parametrize("case_id", IDS)
def test_actual_dashboard_manifest_parity(case_id: str, dashboard_cases: dict[str, Any], tmp_path: Path) -> None:
    case = dashboard_cases[case_id]
    spec = ChartSpec.model_validate(case["spec"]) if case.get("validated") else case["spec"]
    artifact = render(case["data"], spec, "echarts", output_dir=tmp_path)
    manifest = json.loads(next(Path(path) for path in artifact.paths if path.endswith("manifest.json")).read_text())
    assert "error" not in case, case.get("error")
    fields = ("spec", "records", "strategy", "input_count", "output_count")
    python_charts = [{key: child[key] for key in fields} for child in manifest["charts"]]
    if case_id == "minimum":
        for ts_chart, python_chart in zip(case["actual"], python_charts, strict=True):
            assert ts_chart["spec"]["height"] == 280
            python_chart["spec"]["height"] = ts_chart["spec"]["height"]
    assert case["actual"] == python_charts
    assert case["input_count"] == artifact.input_count == max(child["input_count"] for child in manifest["charts"])
    assert artifact.output_count == sum(child["output_count"] for child in case["actual"])
    if case_id == "paths-counts":
        assert artifact.input_count == 24
        assert sum(child["input_count"] for child in case["actual"]) == 26
