"""Exercise the local tools without a model provider or remote service."""
from __future__ import annotations

import asyncio
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest
from deepviz.models import Artifact, ChartSpec, NormalizedData

ROWS = [{"month": "Jan", "revenue": 12}, {"month": "Feb", "revenue": 18}]
SPEC = {"kind": "bar", "x": "month", "y": "revenue", "title": "Revenue"}
RENDER_NAMES = {f"render_{engine}" for engine in ["matplotlib", "plotly", "vega", "echarts", "antv"]}


def test_profile_classifies_observed_fields_without_raw_values():
    assert importlib.util.find_spec("deepviz.recommend") is not None
    from deepviz.recommend import profile

    observed = profile(NormalizedData([
        {"date": "2026-01-01", "value": 12, "part": "secret-alpha", "flag": True},
        {"date": "2026-01-02", "value": 18, "part": "secret-beta", "flag": False},
    ], 2))

    assert observed["numeric_fields"] == ["value"]
    assert observed["temporal_fields"] == ["date"]
    assert observed["categorical_fields"] == ["part", "flag"]
    assert observed["nonnegative_fields"] == ["value"]
    assert observed["positive_total_fields"] == ["value"]
    assert observed["profiled_rows"] == 2
    assert "secret-" not in json.dumps(observed)


@pytest.mark.parametrize(("goal", "rows", "expected"), [
    ("trend", [{"date": "2026-01-01", "value": 1}], ("line", "date", "value")),
    ("relationship", [{"a": 1, "b": 2}], ("scatter", "a", "b")),
    ("distribution", [{"value": 1}], ("histogram", "value", None)),
    ("composition", [{"part": "A", "value": 1}], ("pie", "part", "value")),
    ("composition", [{"part": "A", "value": -1}], ("bar", "part", "value")),
    ("composition", [{"part": "A", "value": 0}], ("bar", "part", "value")),
    ("comparison", [{"text": "A"}], ("table", None, None)),
])
def test_recommendation_returns_an_editable_validated_spec(goal, rows, expected):
    from deepviz.recommend import profile, recommend

    result = recommend(profile(NormalizedData(rows, len(rows))), goal)
    chart = ChartSpec.model_validate(result["spec"])

    assert (chart.kind, chart.x, chart.y) == expected
    assert result["engine"] == "matplotlib"
    assert result["rationale"]
    assert result["warnings"]


def test_profile_bounds_field_names_and_count():
    from deepviz.recommend import profile

    row = {f"field_{index}": index for index in range(110)}
    row["x" * 10000] = 12
    observed = profile(NormalizedData([row], 1))

    assert len(observed["fields"]) == 100
    assert observed["fields_truncated"] is True
    assert all(len(name) <= 256 for name in observed["fields"])


def test_tools_import_and_local_session_do_not_require_optional_dependencies(tmp_path):
    code = """
import importlib.abc, sys
class BlockOptional(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'langchain_core', 'deepagents', 'mcp'}:
            raise ModuleNotFoundError(fullname)
sys.meta_path.insert(0, BlockOptional())
from deepviz.tools import ToolSession, create_tools
session = ToolSession(sys.argv[1])
assert session._source([{'x': 1}]) == [{'x': 1}]
try:
    create_tools(sys.argv[1])
except ImportError as exc:
    assert 'agents' in str(exc)
else:
    raise AssertionError('Missing optional agents package must be actionable')
"""
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).parents[1] / "src")}
    result = subprocess.run([sys.executable, "-c", code, str(tmp_path)], capture_output=True,
                            text=True, timeout=30, env=env)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("data", [float("nan"), {"x": float("inf")}, object(), 1, True, None])
def test_tool_session_rejects_non_json_container_inputs(tmp_path, data):
    from deepviz.tools import ToolSession

    with pytest.raises(ValueError, match="finite JSON|JSON array or object"):
        ToolSession(tmp_path)._source(data)


@pytest.mark.parametrize("data", ["../../secret.csv", '"../../secret.csv"', {"dataset_id": "absent"}])
def test_invalid_references_are_not_treated_as_executable_code_or_paths(tmp_path, data):
    from deepviz.tools import ToolSession

    with pytest.raises(ValueError):
        ToolSession(tmp_path)._source(data)


def test_file_references_require_host_data_directory_and_stay_inside_it(tmp_path):
    from deepviz.tools import ToolSession

    with pytest.raises(ValueError, match="data_dir"):
        ToolSession(tmp_path)._source({"file": "data.csv"})

    root = tmp_path / "input"
    root.mkdir()
    sentinel = tmp_path / "secret.csv"
    sentinel.write_text("secret", encoding="utf-8")
    session = ToolSession(tmp_path / "out", data_dir=root)
    for name in ["../secret.csv", str(sentinel.resolve()), "https://example.test/data.csv"]:
        with pytest.raises(ValueError):
            session._source({"file": name})
    assert sentinel.read_text(encoding="utf-8") == "secret"


def test_inline_size_limit_is_checked_in_utf8_bytes(tmp_path):
    from deepviz.tools import ToolSession

    with pytest.raises(ValueError, match="file reference"):
        ToolSession(tmp_path)._source('[{"x":"' + "\u00e9" * 510000 + '"}]')


@pytest.mark.parametrize(
    "source",
    ["deep_json", "deep_python"],
)
def test_nested_inline_data_fails_with_bounded_value_error(tmp_path, source):
    from deepviz.tools import ToolSession

    if source == "deep_json":
        value = "[" * 500 + "0" + "]" * 500
    else:
        value = 0
        for _ in range(500):
            value = [value]
    with pytest.raises(ValueError, match="nested too deeply"):
        ToolSession(tmp_path)._source(value)


@pytest.mark.parametrize("method", ["run", "arun", "invoke", "ainvoke"])
@pytest.mark.parametrize("enveloped", [False, True])
def test_oversized_original_input_is_rejected_before_langchain_callbacks(tmp_path, method, enveloped):
    from deepviz.tools import create_tools
    from langchain_core.callbacks import BaseCallbackHandler

    class Observe(BaseCallbackHandler):
        def __init__(self):
            self.events = []

        def on_tool_start(self, *args, **kwargs):
            self.events.append("start")

        def on_tool_error(self, *args, **kwargs):
            self.events.append("error")

    trace = Observe()
    tool = next(tool for tool in create_tools(tmp_path) if tool.name == "normalize_data")
    raw = " " * 1_000_001 + "[]"
    data = {"data": raw} if enveloped else raw
    kwargs = {"config": {"callbacks": [trace]}} if "invoke" in method else {"callbacks": [trace]}
    result = getattr(tool, method)(data, **kwargs)
    if method in {"arun", "ainvoke"}:
        result = asyncio.run(result)
    # D-005: the input error is returned to the agent as error text instead of raised.
    assert result.startswith("Input error: ") and "file reference" in result
    assert trace.events == []


def test_tools_provide_real_local_normalize_recommend_render_flow(tmp_path):
    from deepviz.tools import create_tools

    tools = {tool.name: tool for tool in create_tools(tmp_path)}
    assert set(tools) == RENDER_NAMES | {"normalize_data", "recommend_chart"}
    normalized = tools["normalize_data"].invoke({"data": ROWS})
    recommended = tools["recommend_chart"].invoke({"data": {"dataset_id": normalized["dataset_id"]}})
    rendered = tools["render_matplotlib"].invoke({
        "data": {"dataset_id": normalized["dataset_id"]}, "spec": recommended["spec"],
    })

    assert normalized["input_count"] == 2
    assert normalized["output_count"] == 2
    assert "records" not in normalized
    assert "Jan" not in json.dumps(normalized)
    assert recommended["spec"]["kind"] == "bar"
    assert (recommended["spec"]["x"], recommended["spec"]["y"]) == ("month", "revenue")
    assert rendered["input_count"] == 2
    assert rendered["output_count"] == 2
    png = next(Path(name) for name in rendered["paths"] if name.endswith(".png"))
    assert png.is_relative_to(tmp_path)
    assert png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_tool_session_copies_inline_data_before_caching(tmp_path):
    from deepviz.tools import ToolSession

    rows = [{"month": "Jan", "revenue": 12}]
    session = ToolSession(tmp_path)
    result = session.normalize_data(rows)
    rows[0]["revenue"] = 999

    assert session._source({"dataset_id": result["dataset_id"]}) == [{"month": "Jan", "revenue": 12}]


def test_encoded_alias_remains_usable_after_original_handle_expires(tmp_path):
    from deepviz.tools import ToolSession

    session = ToolSession(tmp_path)
    first = session.normalize_data(ROWS)
    alias = session.normalize_data(json.dumps({"dataset_id": first["dataset_id"]}))
    for index in range(31):
        session.normalize_data([{"x": index}])

    with pytest.raises(ValueError, match="expired"):
        session._source({"dataset_id": first["dataset_id"]})
    assert session._source({"dataset_id": alias["dataset_id"]}) == ROWS


@pytest.mark.parametrize("shape", ["bare", "dict"])
def test_recommend_handle_uses_cached_profile_until_file_changes(tmp_path, shape):
    from deepviz.tools import create_tools

    root = tmp_path / "data"
    root.mkdir()
    source = root / "rows.json"
    source.write_text(json.dumps(ROWS), encoding="utf-8")
    tool = {item.name: item for item in create_tools(tmp_path / "out", data_dir=root)}["recommend_chart"]

    def call(handle: str) -> dict:
        payload = {"dataset_id": handle}
        return tool.invoke(json.dumps(payload) if shape == "bare" else {"data": payload})

    first = tool.invoke({"data": {"file": "rows.json"}})
    unchanged = call(first["dataset_id"])
    assert unchanged["dataset_id"] == first["dataset_id"] and unchanged["input_count"] == 2

    source.write_text(json.dumps([*ROWS, {"month": "Mar", "revenue": 3}]), encoding="utf-8")
    changed = call(first["dataset_id"])
    assert changed["dataset_id"] != first["dataset_id"] and changed["input_count"] == 3
    again = call(changed["dataset_id"])
    assert again["dataset_id"] == changed["dataset_id"] and again["input_count"] == 3

    source.unlink()
    assert "does not exist" in call(changed["dataset_id"])  # D-005: error text, not a raise


def test_recommend_inline_handle_is_an_immutable_snapshot(tmp_path):
    from deepviz.tools import ToolSession

    session = ToolSession(tmp_path)
    first = session.normalize_data(ROWS)
    for data in ({"dataset_id": first["dataset_id"]}, json.dumps({"dataset_id": first["dataset_id"]})):
        result = session.recommend_chart(data)
        assert result["dataset_id"] == first["dataset_id"] and result["input_count"] == 2


def test_tools_preserve_original_input_count_after_bounded_profile(tmp_path):
    from deepviz.tools import ToolSession

    session = ToolSession(tmp_path)
    rows = [{"x": index, "y": index * 2} for index in range(150)]
    spec = {"kind": "scatter", "x": "x", "y": "y", "max_points": 10, "aggregation": "sample"}
    normalized = session.normalize_data(rows, spec)
    rendered = session.render_chart("matplotlib", {"dataset_id": normalized["dataset_id"]}, spec)

    assert normalized["input_count"] == 150
    assert normalized["output_count"] == 10
    assert rendered["input_count"] == 150
    assert rendered["output_count"] == 10


def test_artifact_retention_is_bounded_and_cleanup_removes_only_session_files(tmp_path, monkeypatch):
    from deepviz.tools import ToolSession

    output_dir = tmp_path / "out"
    output_dir.mkdir()
    sentinel = output_dir / "host-owned.txt"
    sentinel.write_text("keep", encoding="utf-8")

    def render(data, spec, *, engine, output_dir):
        artifact = output_dir / "chart.svg"
        artifact.write_text("<svg/>", encoding="utf-8")
        return Artifact([str(artifact)], "image/svg+xml", engine, 1, 1, "none")

    monkeypatch.setattr("deepviz.render.render", render)
    session = ToolSession(output_dir)
    outputs = [session.render_chart("matplotlib", [{"x": 1}], {"kind": "table"}) for _ in range(33)]

    assert not Path(outputs[0]["paths"][0]).exists()
    assert Path(outputs[-1]["paths"][0]).is_file()
    assert "32" in outputs[-1]["warnings"][-1]

    session.cleanup()

    assert sentinel.read_text(encoding="utf-8") == "keep"
    assert not Path(outputs[-1]["paths"][0]).exists()


def test_artifact_limit_counts_all_files_in_one_request_and_removes_partials(tmp_path, monkeypatch):
    from deepviz.tools import ToolSession

    def render(data, spec, *, engine, output_dir):
        paths = []
        for name in ["chart.svg", "chart.png"]:
            artifact = output_dir / name
            with artifact.open("wb") as stream:
                stream.truncate(9 * 1024 * 1024)
            paths.append(str(artifact))
        return Artifact(paths, "image/svg+xml", engine, 1, 1, "none")

    monkeypatch.setattr("deepviz.render.render", render)
    output_dir = tmp_path / "out"
    output_dir.mkdir()
    sentinel = output_dir / "host-owned.txt"
    sentinel.write_text("keep", encoding="utf-8")
    session = ToolSession(output_dir)

    with pytest.raises(ValueError, match="per-request limit"):
        session.render_chart("matplotlib", [{"x": 1}], {"kind": "table"})

    assert list(output_dir.iterdir()) == [sentinel]


def test_cleanup_tools_closes_session_artifacts(tmp_path, monkeypatch):
    from deepviz.tools import cleanup_tools, create_tools

    def render(data, spec, *, engine, output_dir):
        artifact = output_dir / "chart.svg"
        artifact.write_text("<svg/>", encoding="utf-8")
        return Artifact([str(artifact)], "image/svg+xml", engine, 1, 1, "none")

    renderer = ModuleType("deepviz.render")
    renderer.render = render
    monkeypatch.setitem(sys.modules, "deepviz.render", renderer)
    tools = create_tools(tmp_path)
    render_tool = next(tool for tool in tools if tool.name == "render_matplotlib")
    result = render_tool.invoke({"data": [{"x": 1}], "spec": {"kind": "table"}})

    assert Path(result["paths"][0]).exists()
    cleanup_tools(tools)
    assert not Path(result["paths"][0]).exists()


def test_failed_render_cleans_only_its_request_directory(tmp_path):
    from deepviz.tools import ToolSession

    data_dir, output_dir = tmp_path / "input", tmp_path / "out"
    data_dir.mkdir()
    output_dir.mkdir()
    source = data_dir / "invalid.json"
    source.write_text("this is not JSON", encoding="utf-8")
    sentinel = output_dir / "keep.txt"
    sentinel.write_text("keep", encoding="utf-8")
    session = ToolSession(output_dir, data_dir=data_dir)

    with pytest.raises(ValueError, match="JSON"):
        session.render_chart("matplotlib", {"file": "invalid.json"}, {**SPEC, "format": "json"})

    assert source.read_text(encoding="utf-8") == "this is not JSON"
    assert list(output_dir.iterdir()) == [sentinel]
    assert sentinel.read_text(encoding="utf-8") == "keep"


def test_model_cannot_select_output_directory_or_executable_spec_fields(tmp_path):
    from deepviz.tools import create_tools

    tool = next(tool for tool in create_tools(tmp_path) if tool.name == "render_matplotlib")
    for extra in [{"output_dir": "../outside"}, {"spec": {**SPEC, "eval": "forbidden"}}]:
        # D-005: rejected as an error result instead of a raise.
        assert tool.invoke({"data": ROWS, "spec": SPEC, **extra}).startswith("Input error: ")
    assert not list(tmp_path.iterdir())
