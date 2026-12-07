"""D-011: public native cells, empty bins and the bounded browser allocation."""
from __future__ import annotations

import hashlib
import importlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from deepviz.models import ChartSpec
from deepviz.render import render

REPO = Path(__file__).resolve().parents[3]
XS, YS = ["010", "001", "110", "101"], ["B", "A", "C"]
VALUES = [[-4, -3, -2, -1], [0, 1, 2, 3], [4, 5, 6, 7]]


def rows(sparse: bool = False) -> list[dict]:
    return [{"column": x, "row": y, "value": VALUES[j][i]}
            for j, y in enumerate(YS) for i, x in enumerate(XS) if not (sparse and (i, j) == (1, 1))]


def public(data: list[dict], folder: Path, **options):
    spec = ChartSpec(kind="heatmap", title="Native heatmap", x="column", y="row", color="value",
                     aggregation="none", max_points=2000, **options)
    artifact = render(data, spec, "plotly", folder)
    manifest = json.loads(next(Path(p) for p in artifact.paths if p.endswith("manifest.json")).read_text())
    assert artifact.input_count == artifact.output_count == len(data)
    assert manifest["charts"][0]["records"] == data
    return artifact, manifest, manifest["native_specs"][0]


@pytest.mark.parametrize("sparse", [False, True])
def test_public_native_grid_preserves_order_values_zero_and_empty_cells(tmp_path, sparse):
    import plotly.graph_objects as go

    _, _, native = public(rows(sparse), tmp_path)
    trace, = native["data"]
    assert isinstance(go.Figure(native).data[0], go.Heatmap)
    assert (trace["x"], trace["y"]) == (XS, YS)
    assert trace["z"] == [VALUES[0], [0, None if sparse else 1, 2, 3], VALUES[2]]
    assert trace["hoverongaps"] is False
    assert trace["colorbar"]["title"]["text"] == "value"


def test_public_inferred_count_retains_actual_counts_and_empty_bins(tmp_path):
    data = [{"column": "010", "row": "B"}] * 3 + [{"column": "001", "row": "A"}]
    artifact = render(data, {"kind": "heatmap", "x": "column", "y": "row"}, "plotly", tmp_path)
    manifest = json.loads(next(Path(p) for p in artifact.paths if p.endswith("manifest.json")).read_text())
    assert (artifact.input_count, artifact.output_count) == (4, 2)
    trace, = manifest["native_specs"][0]["data"]
    assert trace["type"] == "heatmap"
    assert trace["z"] == [[3, None], [None, 1]]
    assert trace["colorbar"]["title"]["text"] == "count"


@pytest.mark.parametrize("n", [999, 1000, 1001, 1200])
def test_public_cap_keeps_all_records_values_and_bounded_payload(tmp_path, n):
    data = [{"column": f"x-{i}", "row": f"y-{i}", "value": i} for i in range(n)]
    artifact, manifest, native = public(data, tmp_path)
    trace, = native["data"]
    assert len(json.dumps(native).encode()) < 150_000
    assert trace["type"] == ("heatmap" if n <= 1000 else "scatter")
    values = trace["z"] if n <= 1000 else trace["marker"]["color"]
    assert list(zip(trace["x"], trace["y"], values, strict=True)) == [
        (f"x-{i}", f"y-{i}", i) for i in range(n)]
    assert values[-1] == n - 1  # The 1,200-row guard retains the actual value 1199.
    if n > 1000:
        assert len(artifact.warnings) == 1
        assert f"{n * n:,}" in artifact.warnings[0] and "1,000,000" in artifact.warnings[0]
        assert "non-empty" in artifact.warnings[0] and "markers" in artifact.warnings[0]
        assert manifest["warnings"] == artifact.warnings
        html = next(Path(p) for p in artifact.paths if p.endswith(".html")).read_text()
        assert artifact.warnings[0] in html
    else:
        assert not artifact.warnings


def test_public_native_grid_still_obeys_the_existing_payload_budget(tmp_path, monkeypatch):
    # A small test-only budget exercises the existing public guard after native expansion.
    monkeypatch.setattr(importlib.import_module("deepviz.render"), "_MAX_RENDER_BYTES", 32768)
    data = [{"column": f"x-{i}", "row": f"y-{i}", "value": i} for i in range(100)]
    with pytest.raises(ValueError, match="renderer payload.*32768 byte budget"):
        public(data, tmp_path)


@pytest.mark.integration
def test_public_real_painter_covers_bins_and_caps_actual_grid_allocation(tmp_path):
    from plotly.offline import get_plotlyjs, get_plotlyjs_version

    if not shutil.which("node") or not (REPO / "node_modules/playwright").is_dir():
        pytest.skip("Needs existing Node and Playwright/Chromium; never installs")
    evidence = REPO / "artifacts/r2-native-heatmap" if os.getenv("GITHUB_ACTIONS") else tmp_path / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    cases = []
    for sparse in (False, True):
        for theme in ("light", "dark"):
            for width in (900, 240):
                data = rows(sparse)
                artifact, manifest, _ = public(data, tmp_path, width=width, height=520, theme=theme)
                name = f"{'sparse' if sparse else 'dense'}-{theme}-{width}"
                (evidence / f"{name}.manifest.json").write_text(json.dumps(manifest))
                cases.append({"id": name, "width": width,
                              "html": next(p for p in artifact.paths if p.endswith(".html")), "rows": data})
    for n in (1000, 1200):
        data = [{"column": f"x-{i}", "row": f"y-{i}", "value": i} for i in range(n)]
        artifact, manifest, _ = public(data, tmp_path, width=900, height=520)
        (evidence / f"budget-{n}.manifest.json").write_text(json.dumps(manifest))
        cases.append({"id": f"budget-{n}", "width": 900,
                      "html": next(p for p in artifact.paths if p.endswith(".html")), "rows": data})
    shutil.copyfile(cases[0]["html"], evidence / "public.chart.html")
    engines = importlib.import_module("deepviz.engines")
    source = Path(engines.__file__).resolve()
    assert source.is_relative_to(REPO / "python/deepviz/src")
    imports = {name: str(Path(module.__file__).resolve()) for name, module in sys.modules.copy().items()
               if name.startswith("deepviz") and getattr(module, "__file__", None)}
    assert all(Path(file).is_relative_to(REPO / "python/deepviz/src") for file in imports.values())
    runtime_hash = hashlib.sha256(get_plotlyjs().encode()).hexdigest()
    request = evidence / "request.json"
    request.write_text(json.dumps(cases), encoding="utf-8")
    (evidence / "source.json").write_text(json.dumps({"pid": os.getpid(), "imports": imports, "engines": str(source),
        "runtime": get_plotlyjs_version(), "runtime_sha256": runtime_hash,
        "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "sha": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()}))
    command = ["node", str(REPO / "tests/browser/v1-r2-native-heatmap-release.mjs"), str(request), str(evidence)]
    process = subprocess.run(command, capture_output=True, text=True, timeout=300, check=False)
    assert process.returncode == 0, process.stderr[-3000:]
    observations = json.loads((evidence / "observations.json").read_text())
    assert len(observations) == 10
    for case, observed in zip(cases, observations, strict=True):
        assert observed["runtime_sha256"] == runtime_hash and observed["runtime"] == get_plotlyjs_version()
        assert observed["errors"] == [] and observed["unexpected"] == [], observed
        assert observed["clipped"] == [], observed
        if case["id"] == "budget-1200":
            assert observed["grid"] is None and observed["points"] == 1200
            continue
        assert observed["axis_types"] == ["category", "category"]
        assert observed["type"] == "heatmap", observed
        assert observed["grid"][0] * observed["grid"][1] <= 1_000_000
        assert observed["cells"] == [[observed["xs"].index(r["column"]), observed["ys"].index(r["row"]), r["value"]]
                                     for r in case["rows"]]
        if not case["id"].startswith("budget"):
            assert observed["xs"] == XS and observed["ys"] == YS
            assert max(observed["edge_errors"]) < 1
            assert observed["empty_alpha"] == ([0] if "sparse" in case["id"] else [])
            assert min(observed["value_alpha"]) == 255  # Includes the real zero-valued cell.
            assert observed["domain"] == [-4, 7] and observed["colorbar"] == "value"
            assert observed["value_rgb"][0] == [68, 1, 84] and observed["value_rgb"][-1] == [253, 231, 37]
