"""D-033: cap Plotly's browser-side Cartesian expansion, not just JSON size."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from deepviz.engines import native_spec
from deepviz.models import ChartSpec
from deepviz.render import render


def _diagonal(n: int) -> list[dict]:
    return [{"column": f"x-{i}", "row": f"y-{i}", "value": i - 1} for i in range(n)]


@pytest.mark.parametrize("n,trace_type,grid_cells", [
    (999, "heatmap", "998,001"),
    (1000, "heatmap", "1,000,000"),
    (1001, "scatter", "1,002,001"),
    (2000, "scatter", "4,000,000"),
])
def test_grid_cap_and_disclosure_preserve_every_nonempty_cell(n, trace_type, grid_cells):
    rows = _diagonal(n)
    native, warnings, kind = native_spec("plotly", rows, ChartSpec(
        kind="heatmap", x="column", y="row", color="value", aggregation="none"))
    trace, = native["data"]
    assert kind == "heatmap"
    assert trace["type"] == trace_type
    assert native["layout"]["xaxis"]["type"] == native["layout"]["yaxis"]["type"] == "category"
    if trace_type == "heatmap":
        assert warnings == []
        assert trace["hoverongaps"] is False
        values = trace["z"]
    else:
        assert trace["mode"] == "markers"
        values = trace["marker"]["color"]
        assert trace["marker"]["colorbar"]["title"]["text"] == "value"
        assert trace["marker"]["showscale"] is True
        assert len(warnings) == 1
        assert grid_cells in warnings[0]
        assert "markers" in warnings[0] and "non-empty" in warnings[0]
    assert list(zip(trace["x"], trace["y"], values, strict=True)) == [
        (f"x-{i}", f"y-{i}", i - 1) for i in range(n)]
    assert len(json.dumps(native)) < 150_000


def test_cap_counts_distinct_nonempty_coordinates_not_row_count():
    rows = _diagonal(1000) + [{"column": "x-1000", "row": "y-1000", "value": None}]
    native, warnings, _ = native_spec("plotly", rows, ChartSpec(
        kind="heatmap", x="column", y="row", color="value", aggregation="none"))
    assert native["data"][0]["type"] == "heatmap"
    assert len(warnings) == 1 and "missing/non-numeric" in warnings[0]


def test_fallback_warning_reaches_artifact_and_manifest(tmp_path):
    artifact = render(_diagonal(1001), {
        "kind": "heatmap", "x": "column", "y": "row", "color": "value", "aggregation": "none",
    }, "plotly", tmp_path)
    assert len(artifact.warnings) == 1 and "1,002,001" in artifact.warnings[0]
    manifest_path = next(Path(p) for p in artifact.paths if p.endswith("manifest.json"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["warnings"] == artifact.warnings
