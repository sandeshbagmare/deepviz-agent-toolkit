"""#140: explicit file guidance survives normalization and tool admission boundaries."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest
from deepviz import normalize
from deepviz.tools import ToolSession, create_tools

PATHS = (
    r"C:\private-token,2026\sales.xlsx", "C:/private-token,2026/sales",
    r"\\host\private-token,2026\sales.txt", "/private-token,2026/sales",
    "exports/private-token,2026.txt", r"exports\private-token,2026",
    "../private-token,2026/sales.xlsx", "./private-token,2026/sales",
)
METHODS = ("normalize_data", "recommend_chart", "render_echarts")
CSV = "label,value\nA,7\n"
ROWS = [{"label": "A", "value": 7}]


def assert_guidance(message: str) -> None:
    assert "content" in message and "pathlib.Path" in message
    assert '{"file": "..."}' in message and "data_dir" in message
    assert "private-token" not in message and "Traceback" not in message


@pytest.mark.parametrize("data", PATHS)
@pytest.mark.parametrize("format", ["auto", "csv", "tsv", "json", "jsonl"])
def test_python_path_text_names_explicit_forms(data: str, format: str) -> None:
    with pytest.raises(ValueError) as rejected:
        normalize(data, {"kind": "table", "format": format})
    assert_guidance(str(rejected.value))


@pytest.mark.parametrize(("data", "format", "expected"), [
    (CSV, "auto", ROWS), ("label\tvalue\nA\t7\n", "tsv", ROWS),
    ("/exports/sales.txt,value\nA,7\n", "auto", [{"/exports/sales.txt": "A", "value": 7}]),
    (json.dumps(ROWS), "auto", ROWS), (json.dumps(ROWS[0]) + "\n", "jsonl", ROWS),
    ('[{"file":"/private-token/sales.txt"}]', "auto", [{"file": "/private-token/sales.txt"}]),
    ("42", "auto", [{"index": 0, "value": 42}]),
    ("12.5", "auto", [{"index": 0, "value": 12.5}]),
    ('"2026/12/07"', "auto", [{"index": 0, "value": "2026/12/07"}]),
    ("2026/12/07", "csv", []), ("12.5.7", "csv", []), ("sales.txt", "csv", []),
    (json.dumps(PATHS[0]), "auto", [{"index": 0, "value": PATHS[0]}]),
])
def test_python_content_keeps_its_parser(data: str, format: str, expected: list) -> None:
    assert normalize(data, {"kind": "table", "format": format}).records == expected


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("encoded", [False, True])
@pytest.mark.parametrize("method", METHODS)
def test_session_path_text_is_actionable(method: str, encoded: bool, path: str, tmp_path: Path) -> None:
    session = ToolSession(tmp_path / "out")
    data = json.dumps(path) if encoded else path
    with pytest.raises(ValueError) as rejected:
        if method == "render_echarts":
            session.render_chart("echarts", data, {"kind": "table"})
        else:
            getattr(session, method)(data)
    assert_guidance(str(rejected.value))
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("encoded", [False, True])
@pytest.mark.parametrize("method", METHODS)
def test_agent_receives_path_guidance_as_error_result(method: str, encoded: bool, tmp_path: Path) -> None:
    pytest.importorskip("langchain_core")
    tools = {tool.name: tool for tool in create_tools(tmp_path / "out")}
    args = {"data": json.dumps(PATHS[0]) if encoded else PATHS[0]}
    if method == "render_echarts":
        args["spec"] = {"kind": "table"}
    result = tools[method].invoke({"name": method, "args": args, "id": "path", "type": "tool_call"})
    assert result.status == "error"
    assert_guidance(str(result.content))


def test_mcp_returns_path_guidance_for_raw_and_encoded_strings(tmp_path: Path) -> None:
    pytest.importorskip("mcp")
    from deepviz.mcp_server import create_server
    from mcp.shared.memory import create_connected_server_and_client_session

    async def exercise() -> None:
        async with create_connected_server_and_client_session(create_server(tmp_path / "out")) as client:
            for method in METHODS:
                for path in PATHS:
                    for data in (path, json.dumps(path)):
                        args = {"data": data}
                        if method == "render_echarts":
                            args["spec"] = {"kind": "table"}
                        result = await client.call_tool(method, args)
                        assert result.isError
                        assert_guidance("\n".join(block.text for block in result.content if block.type == "text"))

    asyncio.run(asyncio.wait_for(exercise(), timeout=60))


@pytest.mark.parametrize("data", [CSV, json.dumps(CSV), "12.5", '"2026/12/07"', "[NaN]"])
def test_tools_still_reject_non_dataset_or_nonfinite_json(data: str, tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        ToolSession(tmp_path / "out").normalize_data(data)


def test_explicit_files_and_inline_json_still_work(tmp_path: Path) -> None:
    path = tmp_path / "private-token,2026.txt"
    path.write_text(CSV, encoding="utf-8")
    assert normalize(path, {"kind": "table"}).records == ROWS
    with pytest.raises(ValueError) as rejected:
        normalize(str(path), {"kind": "table"})
    assert_guidance(str(rejected.value))
    session = ToolSession(tmp_path / "out", data_dir=tmp_path)
    for data in (ROWS, json.dumps(ROWS), {"label": ["A"], "value": [7]}, {"file": path.name}):
        assert session.normalize_data(data)["input_count"] == 1
