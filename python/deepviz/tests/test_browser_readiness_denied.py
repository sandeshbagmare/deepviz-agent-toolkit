"""Missing CDN runtime: readiness must reject and the page must say so (issue #35).

Real Chromium via Node Playwright with every network request aborted. Skips unless Node and an
existing node_modules/playwright are found next to the repo or the venv; never installs.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from deepviz.render import render

REPO = Path(__file__).resolve().parents[3]
ROWS = [{"label": "A & B", "value": 3}, {"label": "C < D", "value": 9}]
SPEC = {"kind": "bar", "x": "label", "y": "value", "aggregation": "none",
        "title": "Offline <literal> & host", "width": 700, "height": 340}
MISSING = {"echarts": "echarts is not defined", "antv": "G2 is not defined"}


def test_denied_runtime_rejects_readiness_with_error_channel_and_keeps_data_table(tmp_path: Path) -> None:
    tools = next((d for d in [REPO, Path(sys.executable).resolve().parents[2]]
                  if (d / "node_modules/playwright/package.json").is_file()), None)
    if shutil.which("node") is None or tools is None:
        pytest.skip("Needs existing Node and node_modules/playwright with Chromium; no install")
    pages = []
    for engine in MISSING:
        artifact = render(ROWS, SPEC, engine, tmp_path / engine)
        pages.append(next(path for path in artifact.paths if path.endswith(".html")))
    process = subprocess.run(["node", str(REPO / "tests/browser/readiness-denied.cjs"), str(tools), *pages],
                             capture_output=True, text=True, timeout=180, check=True)
    results = [json.loads(line) for line in process.stdout.splitlines() if line.startswith("{")]
    assert len(results) == len(MISSING)
    for (engine, message), result in zip(MISSING.items(), results, strict=True):
        assert result["thenable"], engine
        assert result["ready"].startswith("rejected: ") and message in result["ready"], result
        assert message in result["renderError"], result
        assert result["alert"].startswith("Chart rendering failed."), result
        assert result["table"] == ["A & B", "3", "C < D", "9"], result
