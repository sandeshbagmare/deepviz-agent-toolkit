"""Public replay contracts and SRI failure coverage after current-main integration."""
from __future__ import annotations

import importlib
import json
from io import StringIO
from pathlib import Path

import pytest
from deepviz.models import ChartSpec
from deepviz.render import render
from test_browser_acceptance import _artifact, _open, browser, runtimes  # noqa: F401

ENGINES = ["matplotlib", "plotly", "vega", "echarts", "antv"]
ROWS = [{"label": "Alpha", "amount": 12, "other": 7}, {"label": "Beta", "amount": 31, "other": 9}]


@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("as_model", [False, True])
@pytest.mark.parametrize("format_name", ["json", "jsonl", "csv", "tsv", "arrow"])
def test_adapted_dashboard_keeps_each_child_and_reads_source_once(
    engine, theme, as_model, format_name, tmp_path, monkeypatch,
):
    if format_name == "arrow":
        arrow = pytest.importorskip("pyarrow")
        table = arrow.Table.from_pylist(ROWS)
        source = arrow.RecordBatchReader.from_batches(table.schema, table.to_batches(max_chunksize=1))
    else:
        text = {
            "json": json.dumps(ROWS),
            "jsonl": "\n".join(map(json.dumps, ROWS)),
            "csv": "label,amount,other\nAlpha,12,7\nBeta,31,9",
            "tsv": "label\tamount\tother\nAlpha\t12\t7\nBeta\t31\t9",
        }[format_name]
        source = StringIO(text)
    normalizer = importlib.import_module("deepviz.normalize")
    original_source = normalizer._source
    visits = []

    def observe(data, format):
        if data is source:
            visits.append(format)
        return original_source(data, format)

    monkeypatch.setattr(normalizer, "_source", observe)
    spec = {"kind": "dashboard", "x": "label", "format": format_name, "aggregation": "none", "theme": theme,
            "charts": [{"kind": "bar", "y": "amount"}, {"kind": "line", "y": "other"}]}
    artifact = render(source, ChartSpec.model_validate(spec) if as_model else spec, engine, tmp_path)
    manifest = json.loads(next(Path(p) for p in artifact.paths if p.endswith("manifest.json")).read_text())
    assert visits == [format_name]
    assert [child["records"] for child in manifest["charts"]] == [ROWS, ROWS]
    assert [child["spec"]["y"] for child in manifest["charts"]] == ["amount", "other"]
    assert all(child["spec"]["x"] == "label" and child["spec"]["theme"] == theme for child in manifest["charts"])
    assert (artifact.input_count, artifact.output_count) == (2, 4)
    if format_name != "arrow":
        assert not source.closed and source.tell() == len(text)


@pytest.mark.parametrize("budget", ["_MAX_REPLAY_ROW_BYTES", "_MAX_REPLAY_BYTES"])
def test_decoded_object_root_keeps_replay_byte_limits(budget, tmp_path, monkeypatch):
    renderer = importlib.import_module("deepviz.render")
    monkeypatch.setattr(renderer, budget, 64)
    source = StringIO(json.dumps({"label": "Alpha", "amount": 12, "unused": "x" * 80}))
    with pytest.raises(ValueError, match="Dashboard replay.*byte"):
        render(source, {"kind": "dashboard", "format": "json", "x": "label", "y": "amount",
                        "charts": [{"kind": "bar"}]}, "echarts", tmp_path)
    assert not source.closed
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("engine", ENGINES)
def test_object_root_keeps_distinct_child_data_paths(engine, tmp_path):
    data = {"first": [{"label": "Alpha", "amount": 12}], "second": [{"label": "Beta", "amount": 7}]}
    source = StringIO(json.dumps(data))
    artifact = render(source, {"kind": "dashboard", "format": "json", "x": "label", "y": "amount",
                               "aggregation": "none", "charts": [
                                   {"kind": "bar", "data_path": "first"},
                                   {"kind": "line", "data_path": "second"}]}, engine, tmp_path)
    manifest = json.loads(next(Path(p) for p in artifact.paths if p.endswith("manifest.json")).read_text())
    assert [child["records"] for child in manifest["charts"]] == [data["first"], data["second"]]
    assert not source.closed


@pytest.mark.parametrize("engine", ["echarts", "antv"])
@pytest.mark.parametrize("failure", ["tampered", "absent", "denied"])
def test_sri_refuses_changed_or_missing_runtime_and_keeps_data(request, engine, failure, tmp_path):
    chromium = request.getfixturevalue("browser")
    runtime = request.getfixturevalue("runtimes")[engine]
    spec = ChartSpec(x="label", y="amount", aggregation="none")
    path, _ = _artifact(tmp_path, engine, [spec], ROWS)
    original = path.read_bytes()
    with _open(chromium, path, runtime, engine, failure) as (page, seen):
        assert seen["thenable"] and seen["readiness"] == "rejected", seen
        assert seen["render_error"] and seen["rejection"]
        assert page.get_by_role("alert").is_visible()
        page.locator("details").evaluate("element => element.open = true")
        assert page.get_by_role("cell", name="Alpha", exact=True).is_visible()
        assert page.get_by_role("cell", name="12", exact=True).is_visible()
        assert seen["runtime_requests"] == [runtime["url"]]
    assert path.read_bytes() == original


@pytest.mark.parametrize("engine", ["plotly", "echarts", "antv"])
def test_dashboard_display_can_use_available_width(engine, tmp_path):
    artifact = render(ROWS, {"kind": "dashboard", "x": "label", "y": "amount", "width": 1240,
                             "charts": [{"kind": "bar"}, {"kind": "line"}]}, engine, tmp_path)
    html = next(Path(p) for p in artifact.paths if p.endswith(".html")).read_text()
    assert "main{max-width:none;" in html
    if engine == "plotly":
        manifest = json.loads(next(Path(p) for p in artifact.paths if p.endswith("manifest.json")).read_text())
        assert all(native["layout"]["width"] == 610 for native in manifest["native_specs"])
        assert "delete q.layout.width" in html


@pytest.mark.parametrize("engine", ["matplotlib", "vega"])
def test_static_dashboard_companion_does_not_repeat_in_image_panel_titles(engine, tmp_path):
    artifact = render(ROWS, {"kind": "dashboard", "x": "label", "y": "amount",
                             "charts": [{"kind": "bar", "title": "Amount"},
                                        {"kind": "line", "title": "Trend"}]}, engine, tmp_path)
    html = next(Path(p) for p in artifact.paths if p.endswith(".html")).read_text()
    assert html.count('<h2 class="dv-sr-only">') == 2


def test_single_plotly_display_keeps_existing_width(tmp_path):
    path, _ = _artifact(tmp_path, "plotly", [ChartSpec(x="label", y="amount", width=240)], ROWS)
    assert "delete q.layout.width" not in path.read_text()
