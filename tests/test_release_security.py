"""Release-readiness security gate: data-only specs, no remote ingestion, escaping, confinement."""
from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

import pytest
from deepviz import normalize
from deepviz.models import ChartSpec
from deepviz.tools import ToolSession
from pydantic import ValidationError

ROWS = [{"category": "Alpha", "value": 3}, {"category": "Beta", "value": 7}]
SPEC = {"kind": "bar", "x": "category", "y": "value"}
HOSTILE = '</script><script>alert("x")</script><img src=x onerror=alert(1)>'


@pytest.mark.parametrize("extra", [
    {"transform": "__import__('os').system('echo unsafe')"},
    {"expression": "datum.value * 2"},
    {"javascript": "alert(1)"},
    {"data_url": "https://example.com/data.csv"},
    {"python": "lambda row: row"},
])
def test_spec_rejects_unknown_executable_or_remote_fields(extra):
    with pytest.raises(ValidationError):
        ChartSpec.model_validate({**SPEC, **extra})


def test_schema_is_closed_and_has_no_code_slots():
    schema = ChartSpec.model_json_schema()
    assert schema["$defs"]["ChartSpec"]["additionalProperties"] is False
    text = json.dumps(schema).lower()
    for word in ("eval", "javascript", "callback", "function", "expression", "url"):
        assert f'"{word}"' not in text


@pytest.mark.parametrize("value", [
    "https://example.com/data.csv",
    "http://127.0.0.1:8000/secret.json",
    "file:///etc/passwd",
    "data.csv",
])
def test_strings_are_content_not_urls_or_paths(value):
    # A string never triggers a fetch or a file read; it is parsed as inline content.
    with pytest.raises(ValueError):
        normalize(value, ChartSpec.model_validate(SPEC))


def test_explicit_path_object_is_a_local_file(tmp_path: Path):
    source = tmp_path / "rows.json"
    source.write_text(json.dumps(ROWS), encoding="utf-8")
    spec = ChartSpec.model_validate(SPEC)
    assert normalize(source, spec).input_count == 2
    with pytest.raises(ValueError):
        normalize(str(source), spec)


@pytest.mark.parametrize("engine", ["plotly", "vega", "echarts", "antv"])
def test_html_output_escapes_hostile_titles_labels_and_values(tmp_path: Path, engine: str):
    rows = [{"category": HOSTILE, "value": 1}, {"category": "ok", "value": 2}]
    spec = {**SPEC, "title": HOSTILE}
    result = ToolSession(tmp_path / "out").render_chart(engine, rows, spec)
    html_paths = [Path(p) for p in result["paths"] if p.endswith(".html")]
    assert html_paths
    for path in html_paths:
        html = path.read_text(encoding="utf-8")
        assert HOSTILE not in html
        assert '<script>alert("x")</script>' not in html
        assert "<img src=x onerror" not in html


@pytest.mark.parametrize("reference", [
    {"file": "../secret.json"},
    {"file": "/etc/passwd"},
    {"file": "C:\\Windows\\win.ini"},
    {"file": "https://example.com/data.json"},
    {"file": "nested/../../secret.json"},
])
def test_tool_file_references_are_confined_to_data_dir(tmp_path: Path, reference):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (tmp_path / "secret.json").write_text(json.dumps(ROWS), encoding="utf-8")
    session = ToolSession(tmp_path / "out", data_dir=data_dir)
    with pytest.raises(ValueError):
        session.normalize_data(reference, SPEC)


def test_file_references_are_disabled_without_data_dir(tmp_path: Path):
    (tmp_path / "rows.json").write_text(json.dumps(ROWS), encoding="utf-8")
    session = ToolSession(tmp_path / "out")
    with pytest.raises(ValueError, match="data_dir"):
        session.normalize_data({"file": "rows.json"}, SPEC)


def test_path_string_inline_data_is_rejected(tmp_path: Path):
    session = ToolSession(tmp_path / "out", data_dir=tmp_path)
    with pytest.raises(ValueError):
        session.normalize_data(json.dumps(str(tmp_path / "rows.json")), SPEC)


def test_mcp_stdio_session_confines_files_and_artifacts(tmp_path: Path):
    pytest.importorskip("mcp")
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from mcp.shared.exceptions import McpError

    data_dir, out_dir = tmp_path / "data", tmp_path / "out"
    data_dir.mkdir()
    (data_dir / "rows.json").write_text(json.dumps(ROWS), encoding="utf-8")
    (tmp_path / "secret.json").write_text(json.dumps(ROWS), encoding="utf-8")
    src = str(Path(__file__).resolve().parents[1] / "python" / "deepviz" / "src")
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([src, os.environ.get("PYTHONPATH", "")])}
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "deepviz.mcp_server", "--output-dir", str(out_dir), "--data-dir", str(data_dir)],
        env=env,
    )

    async def run() -> None:
        async with stdio_client(params) as (read, write), ClientSession(read, write) as client:
            await client.initialize()
            escaped = await client.call_tool("normalize_data", {"data": {"file": "../secret.json"}, "spec": SPEC})
            assert escaped.isError
            result = await client.call_tool("render_echarts", {"data": {"file": "rows.json"}, "spec": SPEC})
            assert not result.isError
            payload = json.loads(result.content[0].text)
            assert payload["resources"]
            for resource in payload["resources"]:
                assert resource["uri"].startswith("deepviz://artifacts/")
            listed = await client.list_resources()
            for item in listed.resources:
                assert str(item.uri).startswith("deepviz://artifacts/")
            with pytest.raises(McpError):
                await client.read_resource("deepviz://artifacts/../../secret.json")

    asyncio.run(asyncio.wait_for(run(), timeout=90))
    for path in out_dir.rglob("*"):
        assert path.resolve().is_relative_to(out_dir.resolve())
