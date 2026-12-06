"""D-025 (AGT-4, AGT-5, AGT-10): tool inputs that are almost a handle or a file reference.

Agents often send a bare dataset_id string, a path string, or a handle with extra keys. Before D-025
the first two failed with a JSON parser message that did not say how to fix the call, and the third
was silently profiled as one inline record. Now a dict whose ``dataset_id`` or ``file`` key holds a
string next to other keys is rejected with the exact handle form, a dict of columns stays data even
when a column is named ``file`` or ``dataset_id``, errors for id-like and path-like strings name the
explicit form, and the tool and MCP schemas type ``data`` without rejecting anything accepted before.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest
from deepviz.tools import ToolSession

ROWS = [{"month": "Jan", "revenue": 12}, {"month": "Feb", "revenue": 18}]
SPEC = {"kind": "bar", "x": "month", "y": "revenue", "aggregation": "none"}
DATASET_FORM = '{"dataset_id": "<id>"}'
FILE_FORM = '{"file": "<path relative to the data directory>"}'


@pytest.fixture
def session(tmp_path: Path) -> ToolSession:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "rows.json").write_text(json.dumps(ROWS), encoding="utf-8")
    return ToolSession(tmp_path / "out", data_dir=data_dir)


@pytest.mark.parametrize("extra", [{"goal": "trend"}, {"format": "json"}])
def test_handle_with_extra_keys_is_rejected_not_profiled_as_a_record(session: ToolSession, extra: dict):
    handle = session.normalize_data(ROWS)["dataset_id"]
    with pytest.raises(ValueError, match="exactly") as error:
        session.recommend_chart({"dataset_id": handle, **extra})
    assert DATASET_FORM in str(error.value) and handle not in str(error.value)


@pytest.mark.parametrize("extra", [{"format": "csv"}, {"data_path": "rows"}])
def test_file_reference_with_extra_keys_is_rejected_not_profiled_as_a_record(session: ToolSession, extra: dict):
    with pytest.raises(ValueError, match="exactly") as error:
        session.normalize_data({"file": "rows.json", **extra})
    assert FILE_FORM in str(error.value)


@pytest.mark.parametrize("form", ["bare", "json-quoted"])
def test_bare_dataset_id_string_error_says_how_to_wrap_it(session: ToolSession, form: str):
    handle = session.normalize_data(ROWS)["dataset_id"]
    data = handle if form == "bare" else json.dumps(handle)
    with pytest.raises(ValueError) as error:
        session.recommend_chart(data)
    assert '{"dataset_id"' in str(error.value)
    assert "file path" not in str(error.value)


def test_path_string_error_says_how_to_reference_a_file(session: ToolSession, tmp_path: Path):
    with pytest.raises(ValueError) as error:
        session.normalize_data(str(tmp_path / "data" / "rows.json"))
    assert '{"file"' in str(error.value)
    with pytest.raises(ValueError, match="never read as paths") as quoted:
        session.normalize_data(json.dumps("rows.json"))
    assert '{"file"' in str(quoted.value)


@pytest.mark.parametrize("column", ["file", "dataset_id"])
def test_columns_named_like_references_stay_data(session: ToolSession, column: str):
    alone = session.normalize_data({column: ["rows.json", "other.json"]})
    paired = session.normalize_data({column: ["a", "b", "c"], "value": [1, 2, 3]})
    assert (alone["input_count"], paired["input_count"]) == (2, 3)
    assert set(paired["profile"]["fields"]) == {column, "value"}


@pytest.mark.parametrize("call", ["normalize", "recommend", "render", "mcp"])
def test_every_session_call_rejects_partial_references(session: ToolSession, call: str, tmp_path: Path):
    handle = session.normalize_data(ROWS)["dataset_id"]
    cases = (({"dataset_id": handle, "spec": SPEC}, DATASET_FORM), ({"file": "rows.json", "x": 1}, FILE_FORM))
    if call == "mcp":
        pytest.importorskip("mcp")
        from deepviz.mcp_server import create_server
        from mcp.shared.memory import create_connected_server_and_client_session

        async def exercise() -> None:
            server = create_server(tmp_path / "mcp", data_dir=tmp_path / "data")
            async with create_connected_server_and_client_session(server) as client:
                for data, form in (({"dataset_id": "0" * 32, "goal": "trend"}, DATASET_FORM), cases[1]):
                    for name in ("normalize_data", "recommend_chart", "render_echarts"):
                        args = {"data": data, "spec": SPEC} if name.startswith("render") else {"data": data}
                        result = await client.call_tool(name, args)
                        text = "\n".join(block.text for block in result.content if block.type == "text")
                        assert result.isError and form in text, (name, text[:300])

        asyncio.run(asyncio.wait_for(exercise(), timeout=120))
        return
    for data, form in cases:
        with pytest.raises(ValueError, match="exactly") as error:
            if call == "normalize":
                session.normalize_data(data)
            elif call == "recommend":
                session.recommend_chart(data)
            else:
                session.render_chart("vega", data, SPEC)
        assert form in str(error.value)
    assert not list((session.output_dir).glob("vega-*"))


def data_schemas(tmp_path: Path) -> dict[str, dict[str, Any]]:
    from deepviz.tools import create_tools

    return {tool.name: tool.tool_call_schema.model_json_schema()["properties"]["data"]
            for tool in create_tools(tmp_path / "tools", data_dir=tmp_path / "data")}


def test_tool_and_mcp_schemas_type_data_as_records_columns_or_string(session: ToolSession, tmp_path: Path):
    pytest.importorskip("langchain_core")
    pytest.importorskip("mcp")
    from deepviz.mcp_server import create_server
    from mcp.shared.memory import create_connected_server_and_client_session

    async def listed() -> dict[str, dict[str, Any]]:
        server = create_server(tmp_path / "mcp", data_dir=tmp_path / "data")
        async with create_connected_server_and_client_session(server) as client:
            return {tool.name: tool.inputSchema["properties"]["data"] for tool in (await client.list_tools()).tools}

    schemas = {"tools": data_schemas(tmp_path), "mcp": asyncio.run(listed())}
    for layer, by_tool in schemas.items():
        assert len(by_tool) == 7, layer
        for name, schema in by_tool.items():
            assert [item["type"] for item in schema["anyOf"]] == ["array", "object", "string"], (layer, name)
            assert '{"dataset_id"' in schema["description"] and '{"file"' in schema["description"], (layer, name)


def test_inputs_accepted_before_d025_are_still_accepted(session: ToolSession, tmp_path: Path):
    pytest.importorskip("mcp")
    from deepviz.mcp_server import create_server
    from mcp.shared.memory import create_connected_server_and_client_session

    async def exercise() -> None:
        server = create_server(tmp_path / "mcp", data_dir=tmp_path / "data")
        async with create_connected_server_and_client_session(server) as client:
            first = await client.call_tool("normalize_data", {"data": ROWS})
            handle = json.loads(next(block.text for block in first.content if block.type == "text"))["dataset_id"]
            for data in (ROWS, json.dumps(ROWS), {"month": ["Jan", "Feb"], "revenue": [12, 18]}, [1, 2, 3],
                         {"month": "Jan", "revenue": 12}, {"dataset_id": handle}, json.dumps({"dataset_id": handle}),
                         {"file": "rows.json"}):
                result = await client.call_tool("normalize_data", {"data": data})
                assert not result.isError, (data, result.content)

    asyncio.run(asyncio.wait_for(exercise(), timeout=120))
