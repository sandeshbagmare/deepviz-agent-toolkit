"""D-025: explicit references, ordinary columns, and useful public tool schemas."""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

import pytest
from deepviz import tools as tool_module
from deepviz.tools import ToolSession, create_tools

ROWS = [{"month": "Jan", "revenue": 12}, {"month": "Feb", "revenue": 18}]
SPEC = {"kind": "bar", "x": "month", "y": "revenue", "aggregation": "none"}
METHODS = ("normalize_data", "recommend_chart", "render_echarts")
APIS = ("session", "agent", "mcp")
FORMS = {"dataset_id": '{"dataset_id": "<id>"}', "file": '{"file": "<path relative to the data directory>"}'}


@pytest.fixture(scope="module", autouse=True)
def runtime_evidence(record_testsuite_property: Any) -> None:
    imported = Path(tool_module.__file__).resolve()
    assert imported == Path(__file__).resolve().parents[1] / "src" / "deepviz" / "tools.py"
    versions = {}
    for package in ("pytest", "pydantic", "mcp", "langchain-core"):
        try:
            versions[package] = version(package)
        except PackageNotFoundError:
            versions[package] = "not installed"
    record_testsuite_property("agt-d025-runtime", json.dumps({
        "pid": os.getpid(), "python": sys.executable, "version": sys.version, "cwd": str(Path.cwd()),
        "import": str(imported), "tools_sha256": hashlib.sha256(imported.read_bytes()).hexdigest(),
        "versions": versions, "run_id": os.environ.get("GITHUB_RUN_ID"),
    }, sort_keys=True))


def exercise(api: str, root: Path, check: Any) -> None:
    """Run the same assertions through real session, agent, or MCP public calls."""
    data_dir = root / "data"
    data_dir.mkdir()
    (data_dir / "rows.json").write_text(json.dumps(ROWS), encoding="utf-8")

    async def run() -> None:
        if api == "mcp":
            pytest.importorskip("mcp")
            from deepviz.mcp_server import create_server
            from mcp.shared.memory import create_connected_server_and_client_session

            async with create_connected_server_and_client_session(
                create_server(root / "out", data_dir=data_dir),
            ) as client:
                async def call(name: str, data: Any, *, fail: bool = False) -> Any:
                    args = {"data": data, **({"spec": SPEC} if name == "render_echarts" else {})}
                    reply = await client.call_tool(name, args)
                    assert bool(reply.isError) == fail
                    text = "\n".join(block.text for block in reply.content if block.type == "text")
                    return text if fail else json.loads(text)

                await check(call)
        else:
            session = ToolSession(root / "out", data_dir=data_dir)
            tools = {}
            if api == "agent":
                pytest.importorskip("langchain_core")
                tools = {tool.name: tool for tool in create_tools(root / "out", data_dir=data_dir)}

            async def call(name: str, data: Any, *, fail: bool = False) -> Any:
                if api == "agent":
                    args = {"data": data, **({"spec": SPEC} if name == "render_echarts" else {})}
                    reply = tools[name].invoke({"name": name, "args": args, "id": "d025", "type": "tool_call"})
                    assert reply.status == ("error" if fail else "success")
                    return str(reply.content) if fail else json.loads(str(reply.content))
                try:
                    result = (session.render_chart("echarts", data, SPEC) if name == "render_echarts"
                              else getattr(session, name)(data))
                except ValueError as error:
                    assert fail
                    return str(error)
                assert not fail, "Ambiguous or malformed data was accepted"
                return result

            await check(call)

    asyncio.run(asyncio.wait_for(run(), timeout=60))


@pytest.mark.parametrize("api", APIS)
@pytest.mark.parametrize("key", ["file", "dataset_id"])
@pytest.mark.parametrize("encoded", [False, True])
def test_partial_string_references_are_fixed_safe_errors(api: str, key: str, encoded: bool, tmp_path: Path) -> None:
    async def check(call: Any) -> None:
        handle = (await call("normalize_data", ROWS))["dataset_id"]
        source = "private-source/rows.json" if key == "file" else handle
        partial = {key: source, "note": "private-row-marker" * 40}
        for method in METHODS:
            message = await call(method, json.dumps(partial) if encoded else partial, fail=True)
            assert FORMS[key] in message and "exactly" in message
            assert len(message.encode("utf-8")) < 1024
            for private in (source, handle, "private-row-marker", str(tmp_path), "Traceback"):
                assert private not in message
            changed = {key: "another-private-reference", "note": "different-private-row"}
            assert await call(method, json.dumps(changed) if encoded else changed, fail=True) == message
        assert not (tmp_path / "out").exists()

    exercise(api, tmp_path, check)


@pytest.mark.parametrize("api", APIS)
@pytest.mark.parametrize("columns", [
    {"file": ["a", "b"]}, {"dataset_id": ["a", "b"]},
    {"file": ["a", "b"], "value": [1, 2]}, {"dataset_id": ["a", "b"], "value": [1, 2]},
    {"file": ["a", "b"], "dataset_id": ["c", "d"]},
])
def test_list_columns_named_like_references_are_data(api: str, columns: dict, tmp_path: Path) -> None:
    async def check(call: Any) -> None:
        for data in (columns, json.dumps(columns)):
            info = await call("normalize_data", data)
            assert info["input_count"] == info["output_count"] == 2
            assert set(info["profile"]["fields"]) == set(columns)
            advice = await call("recommend_chart", data)
            assert advice["input_count"] == 2
            copied = await call("normalize_data", {"dataset_id": info["dataset_id"]})
            assert copied["input_count"] == 2

    exercise(api, tmp_path, check)


@pytest.mark.parametrize("api", APIS)
def test_previously_valid_inputs_and_live_handles_still_render(api: str, tmp_path: Path) -> None:
    async def check(call: Any) -> None:
        first = await call("normalize_data", ROWS)
        for data, count in (
            (ROWS, 2), (json.dumps(ROWS), 2), ({"month": ["Jan", "Feb"], "revenue": [12, 18]}, 2),
            ([1, 2, 3], 3), (ROWS[0], 1), ({"dataset_id": first["dataset_id"]}, 2),
            (json.dumps({"dataset_id": first["dataset_id"]}), 2),
            ({"file": "rows.json"}, 2), (json.dumps({"file": "rows.json"}), 2),
            ([{"file": "a", "dataset_id": "b"}], 1),
        ):
            assert (await call("normalize_data", data))["input_count"] == count
        file_info = await call("normalize_data", {"file": "rows.json"})
        reference = {"dataset_id": file_info["dataset_id"]}
        assert (await call("recommend_chart", reference))["dataset_id"] == reference["dataset_id"]
        current = [*ROWS, {"month": "Mar", "revenue": 3}]
        (tmp_path / "data" / "rows.json").write_text(json.dumps(current), encoding="utf-8")
        advice = await call("recommend_chart", json.dumps(reference))
        assert advice["input_count"] == 3 and advice["dataset_id"] != reference["dataset_id"]
        rendered = await call("render_echarts", {"dataset_id": advice["dataset_id"]})
        assert rendered["input_count"] == rendered["output_count"] == 3
        manifest = next((tmp_path / "out").rglob("manifest.json"))
        assert json.loads(manifest.read_text(encoding="utf-8"))["charts"][0]["records"] == current

    exercise(api, tmp_path, check)


@pytest.mark.parametrize("api", APIS)
@pytest.mark.parametrize("encoded", [False, True])
def test_bare_ids_name_the_explicit_handle(api: str, encoded: bool, tmp_path: Path) -> None:
    async def check(call: Any) -> None:
        handle = (await call("normalize_data", ROWS))["dataset_id"]
        for method in METHODS:
            message = await call(method, json.dumps(handle) if encoded else handle, fail=True)
            assert FORMS["dataset_id"] in message and handle not in message
            assert "file path" not in message
            if encoded:
                assert "JSON array or object" in message

    exercise(api, tmp_path, check)


@pytest.mark.parametrize("api", APIS)
def test_malformed_handles_and_scalar_json_stay_rejected(api: str, tmp_path: Path) -> None:
    async def check(call: Any) -> None:
        for data, phrase in (
            ({"file": 1}, "relative"), ({"dataset_id": 1}, "Unknown or expired dataset_id"),
            ({"dataset_id": "absent"}, "Unknown or expired dataset_id"),
            ({"file": "../outside.json"}, "escapes"),
            (1, "JSON array or object"), (True, "JSON array or object"), (None, "JSON array or object"),
        ):
            for method in METHODS:
                assert phrase in await call(method, data, fail=True)
        assert not (tmp_path / "out").exists()

    exercise(api, tmp_path, check)


def test_all_seven_agent_and_mcp_tools_publish_the_data_schema(tmp_path: Path) -> None:
    pytest.importorskip("langchain_core")
    pytest.importorskip("mcp")
    from deepviz.mcp_server import create_server
    from mcp.shared.memory import create_connected_server_and_client_session

    tools = create_tools(tmp_path / "agent")
    schemas = [tool.args_schema.model_json_schema()["properties"]["data"] for tool in tools]
    schemas += [tool.tool_call_schema.model_json_schema()["properties"]["data"] for tool in tools]

    async def listed() -> list[dict]:
        async with create_connected_server_and_client_session(create_server(tmp_path / "mcp")) as client:
            discovered = (await client.list_tools()).tools
            assert {tool.name for tool in discovered} == {tool.name for tool in tools}
            return [tool.inputSchema["properties"]["data"] for tool in discovered]

    schemas += asyncio.run(asyncio.wait_for(listed(), timeout=60))
    assert len(schemas) == 21
    for schema in schemas:
        assert [item["type"] for item in schema["anyOf"]] == ["array", "object", "string"]
        assert "columns" in schema["description"] and "JSON" in schema["description"]
        assert '{"dataset_id"' in schema["description"] and '{"file"' in schema["description"]
